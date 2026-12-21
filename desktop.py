"""Сервер интерфейса. Доступ с другого устройства открывает сам преподаватель."""
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread, Lock
from time import monotonic
from urllib.parse import urlsplit

import main
from book import Book

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'
TYPES = {'.html': 'text/html; charset=utf-8', '.js':'text/javascript; charset=utf-8',
         '.css':'text/css; charset=utf-8', '.woff2':'font/woff2', '.svg':'image/svg+xml'}
ROUTES = {
    ('POST','groups'): 'add_group', ('PUT','group'): 'rename_group',
    ('PUT','profile'): 'profile', ('POST','students'): 'student',
    ('PUT','student'): 'student', ('POST','lessons'): 'add_lesson',
    ('PATCH','lesson'): 'edit_lesson', ('DELETE','lesson'): 'delete_lesson',
    ('PUT','homework'): 'homework', ('PUT','attendance'): 'attendance',
    ('POST','fill'): 'fill', ('PUT','review'): 'review', ('PUT','answer'): 'answer',
}


def networks():
    """Предлагаем только адреса адаптеров из частных подсетей."""
    ranges = [ipaddress.ip_network(x) for x in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')]
    try:
        addresses = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        return []
    result = []
    for address in sorted(set(addresses)):
        if not any(ipaddress.ip_address(address) in net for net in ranges):
            continue
        try:
            # Иногда имя компьютера указывает на уже отключённый адаптер.
            with socket.socket() as probe:
                probe.bind((address, 0))
            result.append(address)
        except OSError:
            continue
    return result


class Service:
    def __init__(self):
        self.book = Book()
        self.teacher = secrets.token_urlsafe(32)
        self.guests = {}
        self.listeners = {}
        self.gate = Lock()
        self.testing = Lock()
        self.home = self.listen('127.0.0.1')

    def listen(self, address):
        if address not in self.listeners:
            server = ThreadingHTTPServer((address, 0), Handler)
            server.service = self
            server.host = f'{address}:{server.server_port}'
            self.listeners[address] = server
            Thread(target=server.serve_forever, args=(0.15,), daemon=True).start()
        return 'http://' + self.listeners[address].host + '/'

    def identify(self, key, local):
        with self.gate:
            if local and secrets.compare_digest(self.teacher, key):
                return None
            ticket = self.guests.get(key)
            if ticket and ticket[0] > monotonic() and (local or ticket[2]):
                return ticket[1]
            raise PermissionError('Срок доступа истёк. Попросите у преподавателя новую ссылку.')

    def invite(self, p):
        identity = (p['group'], p['student'])
        self.book.view(identity)
        address = p.get('address', '127.0.0.1')
        if address != '127.0.0.1' and address not in networks():
            raise ValueError('Выберите доступный адрес сети.')
        with self.gate:
            link = self.listen(address)
            key = secrets.token_urlsafe(24)
            self.guests[key] = (monotonic() + 7200, identity, address != '127.0.0.1')
            return {'url':link + '#' + key}

    def revoke(self):
        with self.gate:
            self.guests.clear()
            old = [self.listeners.pop(k) for k in list(self.listeners) if k != '127.0.0.1']
        for srv in old:
            srv.shutdown()
            srv.server_close()

    def close(self):
        self.revoke()
        local = self.listeners.pop('127.0.0.1')
        local.shutdown()
        local.server_close()

    def tests(self):
        if not self.testing.acquire(blocking=False):
            raise ValueError('Проверка уже идёт.')
        try:
            run = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-m', 'unittest',
                                  'discover', '-s', 'tests', '-v'], cwd=ROOT, timeout=100,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 encoding='utf-8', errors='replace',
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            return dict(passed=run.returncode == 0, output=run.stdout)
        except subprocess.TimeoutExpired:
            raise ValueError('Время ожидания проверки истекло.')
        finally:
            self.testing.release()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(12)
        super().setup()

    def log_message(self, *args):
        pass

    def send(self, value, code=200, mime='application/json; charset=utf-8'):
        content = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(content)

    def handle_api(self, path):
        app = self.server.service
        local = self.server.server_address[0] == '127.0.0.1'
        auth = self.headers.get('Authorization','')
        identity = app.identify(auth.removeprefix('Bearer '), local)
        if self.command == 'GET' and path == 'state':
            return app.book.view(identity)
        if identity is not None and (self.command != 'PUT' or path != 'answer'):
            raise PermissionError('Нет доступа к этой операции.')
        if self.command == 'GET' and path == 'addresses':
            return dict(addresses=networks())
        size = int(self.headers.get('Content-Length','0'))
        if not 0 < size <= 65536 or self.headers.get_content_type() != 'application/json':
            raise ValueError('Нужен запрос JSON размером до 64 КБ.')
        p = json.loads(self.rfile.read(size).decode('utf-8'))
        if not isinstance(p,dict):
            raise ValueError('Ожидался объект JSON.')
        if path == 'invites' and self.command == 'POST':
            return app.invite(p)
        if path == 'invites' and self.command == 'DELETE':
            app.revoke()
            return dict(ok=True)
        if path == 'tests' and self.command == 'POST':
            return app.tests()
        operation = ROUTES.get((self.command, path))
        if not operation:
            raise ValueError('Неизвестный адрес или метод.')
        result = app.book.change(operation, p, p['revision'], identity)
        return dict(result=result, state=app.book.view(identity))

    def dispatch(self):
        try:
            if self.headers.get('Host') != self.server.host:
                raise PermissionError('Недопустимый адрес запроса.')
            if self.headers.get('Origin', 'http://' + self.server.host) != 'http://' + self.server.host:
                raise PermissionError('Недопустимый источник запроса.')
            path = urlsplit(self.path).path
            if path.startswith('/api/'):
                return self.send(self.handle_api(path[5:]))
            name = 'index.html' if path == '/' else path[1:]
            file = WEB / name
            if (self.command=='GET' and re.fullmatch(r'[a-zA-Z0-9_.-]+', name)
                    and file.suffix in TYPES and file.is_file()):
                return self.send(file.read_bytes(), mime=TYPES[file.suffix])
            self.send(dict(error='Страница не найдена.'),404)
        except PermissionError as e:
            self.send(dict(error=str(e) if not e.errno else 'Нет прав записи журнала.'),403)
        except RuntimeError as e:
            self.send(dict(error=str(e)),409)
        except (KeyError, TypeError, UnicodeError, json.JSONDecodeError):
            self.send(dict(error='Проверьте поля запроса.'),400)
        except ValueError as e:
            self.send(dict(error=str(e)),400)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except OSError:
            self.send(dict(error='Не удалось выполнить операцию. Проверьте доступ к папке и сети.'),500)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = dispatch


def run():
    folder = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'ParaJournal'
    folder.mkdir(parents=True, exist_ok=True)
    main.DATABASE = folder / 'book.json'
    with main.journal_session():
        service = Service()
        try:
            print(service.home + '#' + service.teacher, flush=True)
            if '--desktop' in sys.argv:
                sys.stdin.readline()   # Окно закрывает канал при выходе.
            else:
                print('Откройте ссылку в браузере. Для выхода нажмите Enter.',flush=True)
                input()
        finally:
            service.close()


if __name__ == '__main__':
    try:
        run()
    except (OSError, ValueError, KeyError, TypeError) as err:
        print('Ошибка запуска. Проверьте папку ParaJournal и закройте вторую копию. ' + str(err),flush=True)
        sys.exit(1)
