// Окно приложения. Логика расписания, отметок и уведомлений остаётся в Python.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

class JournalWindow : Form {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    private readonly string home = AppDomain.CurrentDomain.BaseDirectory;
    private Process service;
    private Label status = new Label();
    private string address;

    [STAThread] static void Main() {
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new JournalWindow());
    }

    JournalWindow() {
        Text = "Пара   |   Электронный журнал";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(760,540);
        WindowState = FormWindowState.Maximized;
        BackColor = Color.FromArgb(246,247,252);
        status.Text = "Пара      /      Открываем журнал...";
        status.Font = new Font("Segoe UI", 15);
        status.ForeColor = Color.FromArgb(51,52,93);
        status.TextAlign = ContentAlignment.MiddleCenter;
        status.Dock = DockStyle.Fill;
        Controls.Add(status);
        Shown += StartJournal;
        FormClosing += StopJournal;
    }

    async void StartJournal(object sender, EventArgs e) {
        try {
            var config = new ProcessStartInfo(Path.Combine(home, "python", "python.exe"), "-B -X utf8 desktop.py --desktop");
            config.WorkingDirectory = Path.Combine(home, "app");
            config.UseShellExecute = false;
            config.CreateNoWindow = true;
            config.RedirectStandardInput = true;
            config.RedirectStandardOutput = true;
            config.RedirectStandardError = true;
            config.StandardOutputEncoding = Encoding.UTF8;
            config.StandardErrorEncoding = Encoding.UTF8;
            service = Process.Start(config);
            address = await service.StandardOutput.ReadLineAsync();
            if (IsDisposed) return;
            if (String.IsNullOrWhiteSpace(address) || !address.StartsWith("http://127.0.0.1:")) {
                status.Text = address ?? ("Не удалось открыть журнал.\n" + await service.StandardError.ReadToEndAsync());
                return;
            }
        } catch (Exception err) {
            status.Text = "Не удалось запустить программу.\n" + err.Message;
            return;
        }
        try {
            await OpenWindow();
        } catch (Exception) {
            if (IsDisposed) return;
            status.BringToFront();
            status.Text = "Откройте журнал в браузере. Оставьте это окно открытым.";
            var open = new Button {Text="Открыть журнал в браузере", Height=58, Dock=DockStyle.Bottom};
            open.Click += delegate { OpenBrowser(); };
            Controls.Add(open);
            open.BringToFront();
            OpenBrowser();
        }
    }

    async System.Threading.Tasks.Task OpenWindow() {
        var folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ParaJournal", "WebView");
        var env = await CoreWebView2Environment.CreateAsync(null, folder);
        if (IsDisposed) return;
        var frame = new WebView2 { Dock=DockStyle.Fill };
        Controls.Add(frame);
        await frame.EnsureCoreWebView2Async(env);
        if (IsDisposed) return;
        var web = frame.CoreWebView2;
        web.Settings.AreDefaultContextMenusEnabled = false;
        web.Settings.IsStatusBarEnabled = false;
        web.Settings.AreDevToolsEnabled = false;
        web.Settings.AreHostObjectsAllowed = false;
        web.Settings.IsWebMessageEnabled = false;
        web.NewWindowRequested += (s,e) => { e.Handled = true; };
        web.NavigationStarting += (s,e) => {
            if (!e.Uri.StartsWith(address.Split('#')[0], StringComparison.Ordinal)) e.Cancel=true;
        };
        web.Navigate(address);
        frame.BringToFront();
    }

    void OpenBrowser() {
        try {Process.Start(new ProcessStartInfo(address) {UseShellExecute=true});}
        catch (Exception err) {status.Text = "Не удалось открыть браузер.\n" + err.Message;}
    }

    void StopJournal(object sender, FormClosingEventArgs args) {
        if (service == null) return;
        try {
            service.StandardInput.Close();
            if (!service.WaitForExit(3500)) service.Kill();
        } catch (Exception) {}
        service.Dispose();
    }
}
