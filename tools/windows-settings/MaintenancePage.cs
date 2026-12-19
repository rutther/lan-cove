using System;
using System.IO;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        string MaintenanceTitle(string kind)
        {
            switch (kind)
            {
                case "backup": return T("备份目录", "Back up folder");
                case "migrate": return T("迁移目录", "Move folder");
                case "verify": return T("检查文件完整性", "Verify files");
                default: return T("清理缓存", "Clean cache");
            }
        }

        async Task<FrameworkElement> MaintenancePage(string kind)
        {
            var storage = await pipe.Request("storage", new { instance_id = Current.String("instance_id") });
            string instance = Current.String("instance_id");
            Func<Task<Record>> read = () => pipe.Request("storage-work-status", new { instance_id = instance, kind = kind });
            Record live = await read();
            var panel = new StackPanel();
            panel.Children.Add(Truncated(Current.String("name")+"  ·  "+Current.String("root"),13,true));
            panel.Children.Add(Gap(8));
            string description;
            switch (kind)
            {
                case "backup": description = T("把目录、版本记录和已入库文件打包为 ZIP。外部原件仍需单独备份。",
                    "Save catalog records, versions and files in the library as a ZIP. Back up external originals separately."); break;
                case "migrate": description = T("复制并核验存储库。搬迁期间会暂停写入，完成后可打开新库，旧库保留为只读。",
                    "Copy and verify the library. Writing pauses during the move. The new library can be opened after verification, and the old library remains read-only."); break;
                case "verify": description = T("逐个读取入库文件，与保存时的校验值比对。",
                    "Read each stored file and compare it with its recorded checksum."); break;
                default: description = T("先检查可释放的空间。确认后清理可重新生成的缓存文件。",
                    "Check how much space can be recovered, then confirm removal of rebuildable cache files."); break;
            }
            var subtitle = Text(description, 14, Muted); subtitle.TextWrapping = TextWrapping.Wrap;
            panel.Children.Add(subtitle);
            var field = new TextBox { Height = 38, Text = formPath };
            Identify(field, "maintenance-target", T("目标位置", "Destination"));
            bool destinationRequired = kind == "backup" || kind == "migrate";
            FrameworkElement destinationRow = null;
            if (destinationRequired)
            {
                var choose = Button(T("选择位置", "Choose location"), "maintenance-pick", () => {
                    if (kind == "backup")
                    {
                        var dialog = new Microsoft.Win32.SaveFileDialog {
                            FileName = Current.String("name") + "-backup.zip",
                            DefaultExt = ".zip", AddExtension = true, Filter = T("整库备份|*.zip", "Library backup|*.zip"),
                            OverwritePrompt = false
                        };
                        if (dialog.ShowDialog(this) == true) field.Text = dialog.FileName;
                    }
                    else
                    {
                        string folder = FolderDialog.Select(this, T("选择新库的上级目录", "Choose the new library's parent folder"));
                        if (folder != null) field.Text = Path.Combine(folder, Path.GetFileName(Current.String("root")) + T("-迁移", "-moved"));
                    }
                }, glyph: "chooser", iconFirst: true);
                var destination = new StackPanel { Margin = new Thickness(0, 12, 0, 0) };
                destination.Children.Add(Text(kind == "backup" ? T("ZIP 保存路径", "Backup ZIP path") : T("新存储库完整路径", "Full path of the new library"), 13, Muted));
                destination.Children.Add(Gap(5));
                destination.Children.Add(PickerRow(field, choose));
                destinationRow = destination;
                panel.Children.Add(destinationRow);
            }
            var heading = Text("", 18, Black, true); heading.Margin = new Thickness(0, 17, 0, 5);
            var details = Text("", 13, Muted); details.TextWrapping = TextWrapping.Wrap;
            panel.Children.Add(heading); panel.Children.Add(details);

            Action<Record> render = null;
            var prepare = Button(kind == "cleanup" ? T("计算可清理空间", "Estimate space") :
                kind == "verify" ? T("准备校验", "Prepare verification") :
                T("检查目标位置", "Check destination"), "maintenance-prepare", () => Run(async () => {
                render(await pipe.Request("storage-work-start", new { instance_id = instance, kind = kind, target = formPath }));
            }), "blue");
            Action<string> change = action => Run(async () => {
                var updated = await pipe.Request("storage-work-act", new {
                    instance_id = instance, kind = kind, job = live.String("id"), action = action
                });
                if (!closed) render(updated);
            });
            var execute = Button(T("开始作业", "Start operation"), "maintenance-execute", () => change("execute"), "blue");
            var pause = Button(T("暂停", "Pause"), "maintenance-pause", () => change("pause"));
            var resume = Button(T("继续", "Resume"), "maintenance-resume", () => change("resume"), "blue");
            var cancel = Button(T("取消作业", "Cancel operation"), "maintenance-cancel", () => change("cancel"));
            var open = Button(T("切换到新库", "Open moved library"), "maintenance-open", () => OpenLibrary(live.String("output"), ""), "blue");
            var actions = new WrapPanel { Margin = new Thickness(0, 13, 0, 0) };
            foreach (Button button in new[] { prepare, execute, resume, pause, cancel, open })
            {
                button.Margin = new Thickness(0, 0, 8, 0); actions.Children.Add(button);
            }
            panel.Children.Add(actions);


            render = state => {
                live = state;
                string phase = state.String("state");
                bool newTask = phase.Length == 0 || phase == "committed" || phase == "cancelled" || phase == "prepare-failed";
                bool ready = phase == "preflight";
                bool paused = phase == "paused" || phase == "interrupted" || phase == "failed_recoverable";
                string detail = state.String("message");
                switch (phase)
                {
                    case "preparing": heading.Text = T("正在检查", "Checking requirements"); break;
                    case "preflight":
                        heading.Text = T("检查完成，可开始", "Ready to start");
                        if (state.Number("estimated") >= 0) detail = T("预计需要空间 ", "Estimated space needed: ") + SpaceText(state.Number("estimated"));
                        if (state.Number("reclaimable") >= 0) detail = T("可释放空间 ", "Space that can be recovered: ") + SpaceText(state.Number("reclaimable"));
                        break;
                    case "running":
                        heading.Text = T("正在执行", "In progress");
                        if (state.Number("processed") > 0) detail = T("已处理 ", "Processed: ") + SpaceText(state.Number("processed"));
                        break;
                    case "pausing": heading.Text = T("正在暂停", "Pausing"); break;
                    case "paused": heading.Text = T("已暂停", "Paused"); break;
                    case "interrupted": heading.Text = T("上次作业已中断", "The previous operation was interrupted"); break;
                    case "prepare-failed":
                    case "failed_recoverable": heading.Text = T("作业未完成", "The operation did not finish"); break;
                    case "cancelled": heading.Text = T("已取消", "Cancelled"); break;
                    case "committed":
                        heading.Text = T("已完成", "Complete");
                        detail = state.String("output");
                        if (state.Number("objects") >= 0)
                            detail = T("已核验文件对象 ", "File objects verified: ") + state.Number("objects") + (detail.Length == 0 ? "" : "\n" + detail);
                        if (state.Number("freed") >= 0) detail = T("已释放 ", "Space recovered: ") + SpaceText(state.Number("freed"));
                        break;
                    default: heading.Text = ""; break;
                }
                details.Text = detail;
                details.Visibility = detail.Length == 0 ? Visibility.Collapsed : Visibility.Visible;
                heading.Visibility = heading.Text.Length == 0 ? Visibility.Collapsed : Visibility.Visible;
                prepare.Visibility = newTask ? Visibility.Visible : Visibility.Collapsed;
                prepare.IsEnabled = !destinationRequired || formPath.Length > 0;
                if (destinationRow != null) destinationRow.IsEnabled = newTask;
                if (destinationRequired && !newTask && field.Text != state.String("target") && state.String("target").Length > 0)
                    field.Text = state.String("target");
                execute.Visibility = ready ? Visibility.Visible : Visibility.Collapsed;
                pause.Visibility = (kind == "backup" || kind == "migrate") && phase == "running" &&
                    (state.String("stage") == "prepared" || state.String("stage") == "copying") ? Visibility.Visible : Visibility.Collapsed;
                resume.Visibility = paused ? Visibility.Visible : Visibility.Collapsed;
                cancel.Visibility = (ready || paused) && state.String("stage") != "switching" ? Visibility.Visible : Visibility.Collapsed;
                open.Visibility = kind == "migrate" && phase == "committed" && state.String("output").Length > 0 ? Visibility.Visible : Visibility.Collapsed;
            };
            field.TextChanged += delegate { formPath = field.Text.Trim(); prepare.IsEnabled = formPath.Length > 0; };
            render(live);
            PollPage(read, render);
            var block = Inset(panel,10);
            block.Loaded += delegate { block.BringIntoView(); };
            return Storage(storage, block);
        }

        static string SpaceText(long bytes)
        {
            if (bytes < 1024) return bytes + " B";
            if (bytes < 1024 * 1024) return (bytes / 1024.0).ToString("0.#") + " KiB";
            if (bytes < 1024L * 1024 * 1024) return (bytes / (1024.0 * 1024)).ToString("0.#") + " MiB";
            return (bytes / (1024.0 * 1024 * 1024)).ToString("0.##") + " GiB";
        }
    }
}
