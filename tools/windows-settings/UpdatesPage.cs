using System;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Threading;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        DispatcherTimer pageTimer;

        void StopPagePolling()
        {
            if (pageTimer == null) return;
            pageTimer.Stop();
            pageTimer = null;
        }

        void PollPage(Func<Task<Record>> read, Action<Record> render)
        {
            var timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(650) };
            bool observing = false;
            timer.Tick += async delegate {
                if (working || observing || closed || pageTimer != timer) return;
                observing = true;
                try
                {
                    var state = await read();
                    if (pageTimer == timer && !working && !closed) render(state);
                }
                catch (Exception error) { if (pageTimer == timer && !closed) Report(error.Message, true); }
                finally { observing = false; }
            };
            pageTimer = timer;
            timer.Start();
        }

        async Task<FrameworkElement> UpdatePage()
        {
            var content = Body(T("软件更新", "Software updates"));
            Record live = await pipe.Request("update", new { action = "status" });
            var info = new StackPanel();
            var badge = Text(T("已安装 ", "Installed ") + live.String("current_label"), 13, Muted);
            var title = Text("", 17);
            var illustration = ReleaseArt("idle");
            var checkedAt = Text("", 12, Muted);
            string lastGraphic = "";
            var details = Text("", 14, Muted); details.TextWrapping = TextWrapping.Wrap;
            var progress = new ProgressBar { Height = 6, Maximum = 1, Foreground = Blue, Background = Soft, Margin = new Thickness(0, 13, 0, 0) };
            Identify(progress, "update-progress", T("下载进度", "Download progress"));
            info.HorizontalAlignment = HorizontalAlignment.Stretch;
            var topSpace = Gap(0);
            info.Children.Add(topSpace);
            info.Children.Add(illustration);
            info.Children.Add(Gap(6));
            info.Children.Add(title);
            info.Children.Add(Gap(5));
            info.Children.Add(badge);
            info.Children.Add(details);
            details.Margin = new Thickness(8,10,8,0);
            foreach (var label in new[] { title, badge, details, checkedAt })
                label.TextAlignment = TextAlignment.Center;
            progress.MaxWidth=310;
            info.Children.Add(progress);
            var notes = Text("", 13);
            notes.TextWrapping = TextWrapping.Wrap;
            var disclosure = new Expander { Header = T("版本说明", "Release notes"), Content = notes, Foreground = Black };
            notes.Margin = new Thickness(0,9,0,0);
            var notesCard = WrapCard(disclosure);
            notesCard.Margin = new Thickness(0,14,0,0);
            var actions = new WrapPanel { HorizontalAlignment = HorizontalAlignment.Center, Margin = new Thickness(0,18,0,0) };
            Action<Record> render = null;
            Action<string> request = action => Run(async () => {
                var response = await pipe.Request("update", new {
                    action = action, version = live.String("latest"), digest = live.String("latest_digest"), instance_id = Current.String("instance_id")
                });
                if (!closed && screen == "updates") render(response);
                if (action == "install") Report(T("正在打开独立安装助手。", "Opening the independent installer."));
            });
            var check = Button(T("检查更新", "Check for updates"), "update-check", () => request("check"), "blue", glyph: "refresh", iconFirst: true);
            var download = Button(T("下载更新", "Download update"), "update-download", () => request("download"), "blue");
            var install = Button(T("安装并重新打开存储库", "Install and reopen the library"), "update-install", () => request("install"), "blue");
            var recover = Button(T("查看恢复选项", "Review recovery options"), "update-recover", () => request("recover"), "blue");
            foreach (var button in new[] { check, download, install, recover })
            {
                button.Margin = new Thickness(4, 0, 4, 6);
                actions.Children.Add(button);
            }
            info.Children.Add(actions);
            info.Children.Add(Gap(6));
            info.Children.Add(checkedAt);
            // Fit the illustration and the controls in short viewports before scrolling.
            Action fit = delegate {
                double height = page.ActualHeight;
                illustration.Width = illustration.Height = Math.Min(130, Math.Max(64, height - 235));
                topSpace.Height = Math.Max(0, (height - 340) * 0.40);
            };
            SizeChangedEventHandler resize = delegate { fit(); };
            info.Loaded += delegate { fit(); page.SizeChanged += resize; };
            info.Unloaded += delegate { page.SizeChanged -= resize; };
            content.Children.Add(info);
            content.Children.Add(notesCard);
            render = record => {
                live = record;
                string state = live.String("state"), latest = live.String("latest_label");
                bool recovery = live.Flag("recovery"), downloading = state == "downloading";
                bool busy = state == "checking" || downloading || state == "installing" || state == "restarting";
                bool installable = live.Flag("installable"), available = state == "available";
                bool retry = state == "error" && live.String("phase") == "downloading";
                bool prepared = available && live.Flag("package_ready");
                string graphic = recovery ? "error" : prepared ? "verified" : state;
                if (graphic != lastGraphic)
                {
                    illustration.Source = ReleaseArt(graphic).Source;
                    lastGraphic = graphic;
                }
                long when = live.Timestamp("checked");
                checkedAt.Text = when > 0 ? T("上次检查  ", "Last checked  ") +
                    DateTimeOffset.FromUnixTimeSeconds(when).LocalDateTime.ToString("yyyy-MM-dd  HH:mm") : "";
                badge.Text = T("已安装 ", "Installed ") + live.String("current_label");
                if (recovery) title.Text = T("上次更新需要恢复", "The last update needs recovery");
                else if (prepared) title.Text = T("安装包已校验", "Update package verified");
                else if (available) title.Text = T("可更新到 ", "Update available: ") + latest;
                else if (state == "current") title.Text = T("已是最新版本", "You're up to date");
                else if (downloading) title.Text = T("正在下载更新", "Downloading the update");
                else if (state == "checking") title.Text = T("正在检查更新", "Checking for updates");
                else if (state == "installing" || state == "restarting") title.Text = T("安装助手正在更新", "The installer is applying the update");
                else if (state == "error") title.Text = retry ? T("下载未完成", "The download did not finish")
                    : T("检查更新未完成", "Could not check for updates");
                else title.Text = T("检查正式版本", "Check for a stable release");

                details.Text = live.String("message");
                if (!recovery && details.Text.Length == 0)
                {
                    if (available && !installable)
                        details.Text = T("请通过原安装方式更新此版本。", "Update this copy using its original installation method.");
                    else if (prepared)
                        details.Text = T("安装时会短暂关闭存储库。保存工作后再安装。", "Installation briefly stops the library. Save your work before installing.");
                    else if (downloading)
                        details.Text = T("下载期间可继续使用存储库。", "You can use the library while the update downloads.");
                }
                details.Visibility = details.Text.Length == 0 ? Visibility.Collapsed : Visibility.Visible;
                check.IsEnabled = !busy && !recovery;
                bool secondary = installable && (available || retry);
                check.Background = secondary ? White : Blue;
                check.Foreground = busy ? Muted : secondary ? Black : White;
                check.BorderBrush = secondary ? Line : Blue;
                check.Visibility = recovery || busy ? Visibility.Collapsed : Visibility.Visible;
                download.Visibility = !recovery && installable && (available || retry) && !prepared ? Visibility.Visible : Visibility.Collapsed;
                recover.Visibility = recovery ? Visibility.Visible : Visibility.Collapsed;
                install.Visibility = !recovery && installable && prepared && Current.Exists ? Visibility.Visible : Visibility.Collapsed;
                progress.Visibility = downloading ? Visibility.Visible : Visibility.Collapsed;
                long total = live.Number("total_bytes");
                progress.IsIndeterminate = downloading && total <= 0;
                progress.Value = downloading && total > 0
                    ? Math.Max(0.0, Math.Min(1.0, (double) live.Number("downloaded_bytes") / total)) : 0;
                if (downloading && total > 0)
                    title.Text += "  " + Math.Floor(progress.Value * 100) + "%";
                string notesText = live.String("notes").Trim();
                if (state == "current" && live.String("latest_label") != live.String("current_label")) notesText = "";
                if (notes.Text != notesText)
                {
                    notes.Text = notesText;
                    disclosure.IsExpanded = available;
                }
                notesCard.Visibility = notesText.Length == 0 ? Visibility.Collapsed : Visibility.Visible;
            };
            render(live);
            PollPage(() => pipe.Request("update", new { action = "status" }), render);
            return content;
        }
    }
}
