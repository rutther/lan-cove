using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        sealed class NetworkDraft
        {
            public string Identity, Host, Port;
            public bool Shared, Guest;
            public NetworkDraft(Record current)
            {
                Identity = current.String("instance_id");
                Host = current.Flag("shared") ? current.String("bind") : "";
                Port = current.Integer("port").ToString(CultureInfo.InvariantCulture);
                Shared = current.Flag("shared");
                Guest = current.Flag("lan_browse");
            }

            public bool Changed(Record current)
            {
                return Shared != current.Flag("shared") || Guest != current.Flag("lan_browse")
                    || Port != current.Integer("port").ToString(CultureInfo.InvariantCulture)
                    || (Shared && Host != current.String("bind"));
            }
        }

        NetworkDraft draft;

        FrameworkElement Network()
        {
            var content = Body(T("网络设置", "Network settings"));
            var current = Current;
            if (!current.Exists)
            {
                content.Children.Add(Text(T("打开存储库后可应用网络设置。", "Open a library to configure network access."), 15));
                return content;
            }
            if (draft == null || draft.Identity != current.String("instance_id")) draft = new NetworkDraft(current);
            content.Children.Add(AddressCard(current));
            content.Children.Add(Gap(8));
            content.Children.Add(Truncated(current.String("name")+"   ·   "+Permission(current),13));
            content.Children.Add(Gap(12));
            var form = new StackPanel();
            form.Children.Add(Text(T("访问权限", "Access"), 15, Black, true));
            form.Children.Add(Gap(8));
            var lan = Toggle(T("允许局域网设备访问", "Allow local network access"),
                T("同一网络中的设备可以访问览库。", "Devices on this network can reach LAN-COVE."),
                "network-lan", draft.Shared, form);
            form.Children.Add(Rule());
            var guest = Toggle(T("允许免密浏览", "Allow browsing without a key"),
                T("访客可浏览和下载。写入需要授权。", "Guests can browse and download. Writing requires permission."),
                "network-guest", draft.Guest, form);
            form.Children.Add(Gap(10));
            var fields = Split(0, 92, 10);
            var addressField = new StackPanel();
            addressField.Children.Add(Text(T("监听地址", "Listen address"), 13, Muted));
            addressField.Children.Add(Gap(5));
            var addresses = snapshot.List("interfaces").ToArray();
            var address = new Button { Height = 34, Style = (Style) FindResource("Action"), HorizontalContentAlignment = HorizontalAlignment.Stretch };
            Identify(address, "network-adapter", T("选择监听地址", "Choose listen address"));
            var menu = Menu(address);
            var portField = new StackPanel();
            var label = Text(T("端口", "Port"), 13, Muted);
            portField.Children.Add(label); portField.Children.Add(Gap(5));
            var port = new TextBox { Text = draft.Port, Height = 34, MaxLength = 5 };
            Identify(port, "network-port", T("端口", "Port"));
            System.Windows.Automation.AutomationProperties.SetLabeledBy(port, label);
            portField.Children.Add(port);
            addressField.Children.Add(address);
            fields.Children.Add(addressField);
            Add(fields, portField, 0, 2);
            form.Children.Add(fields);
            content.Children.Add(WrapCard(form));
            content.Children.Add(Gap(7));

            var buttons = Row();
            buttons.HorizontalAlignment = HorizontalAlignment.Right;
            var note = Text("", 13, Muted);
            note.TextWrapping = TextWrapping.Wrap;
            var discard = Button(T("放弃更改", "Discard changes"), "network-discard", () => {
                draft = null; Run(Render);
            });
            var apply = Button(T("应用更改", "Apply changes"), "network-apply", () => Run(async () => {
                ChangeSnapshot(await pipe.Request("network", new { instance_id = draft.Identity, shared = draft.Shared,
                    lan_browse = draft.Guest, host = draft.Host, port = int.Parse(draft.Port, CultureInfo.InvariantCulture) }));
                draft = null; await Render();
                Report(T("已应用网络设置。", "Network settings applied."));
            }), "blue");
            buttons.Children.Add(discard); buttons.Children.Add(Space(8)); buttons.Children.Add(apply);
            content.Children.Add(note); content.Children.Add(Gap(7)); content.Children.Add(buttons);

            Action update = delegate {
                int number;
                bool validPort = int.TryParse(draft.Port, NumberStyles.None, CultureInfo.InvariantCulture, out number) && number > 0 && number <= 65535;
                bool validAddress = !draft.Shared || addresses.Any(x => x.String("address") == draft.Host);
                address.IsEnabled = draft.Shared && addresses.Length > 0;
                guest.IsEnabled = draft.Shared;
                var selected = addresses.FirstOrDefault(item => item.String("address") == draft.Host);
                string value = !draft.Shared ? "127.0.0.1" : selected == null ? T("选择监听地址", "Choose listen address") : NetworkName(selected);
                var selectedText = Truncated(value,13);
                address.Content = Pair(selectedText,Symbol("chevron",12,Muted));
                foreach (MenuItem item in menu.Items) item.IsChecked = (string)item.Tag == draft.Host;
                apply.IsEnabled = validPort && validAddress && draft.Changed(current);
                discard.IsEnabled = draft.Changed(current);
                note.Text = !validPort ? T("请输入 1 至 65535 之间的端口。", "Enter a port from 1 to 65535.")
                    : !validAddress ? T("请选择在线的局域网地址。", "Choose an available local network address.")
                    : apply.IsEnabled && (draft.Shared != current.Flag("shared") || (draft.Shared && draft.Host != current.String("bind")) || number != current.Integer("port"))
                    ? T("应用后访问地址将改为 ", "New address after applying: ") + "http://" + (draft.Shared ? draft.Host : "127.0.0.1") + ":" + number + "/"
                    : "";
                note.Visibility = note.Text.Length>0 ? Visibility.Visible : Visibility.Collapsed;
            };
            foreach (var item in addresses)
            {
                string ip = item.String("address");
                var option = MenuItem(NetworkName(item), () => { draft.Host = ip; update(); });
                option.Tag = ip;
                menu.Items.Add(option);
            }
            lan.Click += delegate {
                draft.Shared = lan.IsChecked == true;
                if (draft.Shared && draft.Host.Length == 0 && addresses.Length > 0) draft.Host = addresses[0].String("address");
                update();
            };
            guest.Click += delegate { draft.Guest = guest.IsChecked == true; update(); };
            port.TextChanged += delegate { draft.Port = port.Text; update(); };
            update();
            return content;
        }

        static string NetworkName(Record adapter)
        {
            string name = adapter.String("name");
            return name.Length > 0 ? name + " · " + adapter.String("address") : adapter.String("address");
        }

        CheckBox Toggle(string name, string description, string id, bool value, StackPanel owner)
        {
            var switchControl = new CheckBox { Style = (Style) FindResource("Switch"), IsChecked = value, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center };
            Identify(switchControl, id, name);
            var row = Split(0, 56, 10);
            var details = new StackPanel { Margin = new Thickness(0, 6, 0, 6) };
            details.Children.Add(Text(name, 14, Black, true));
            var help = Text(description, 13, Muted);
            help.TextWrapping = TextWrapping.Wrap;
            details.Children.Add(help);
            row.Children.Add(details); Add(row, switchControl, 0, 2);
            owner.Children.Add(row);
            return switchControl;
        }

        FrameworkElement Storage(Record data, FrameworkElement work = null)
        {
            var body = Body(T("存储设置", "Storage settings"));
            var write = data.Child("write");
            body.Children.Add(Truncated(T("操作目录  ","Folder  ") + Current.String("name") + "   ·   " + data.String("root"),13,true));
            body.Children.Add(Gap(6));
            if (!write.Flag("online"))
                body.Children.Add(Text(T("写入位置离线。请连接原磁盘或选择其他位置。", "Upload location offline. Reconnect the drive or choose another location."), 13, Attention));
            body.Children.Add(Gap(8));
            var row = Split(0, 145, 8);
            row.Children.Add(Text(T("存储位置", "Storage locations"), 15, Black, true));
            var add = Button(T("添加位置", "Add location"), "storage-add", () => Navigate("storage-add"), "black", glyph: "folder", iconFirst: true);
            add.HorizontalAlignment = HorizontalAlignment.Right; Add(row, add, 0, 2);
            body.Children.Add(row); body.Children.Add(Gap(9));
            body.Children.Add(Location(T("内置存储", "Built-in storage"), data.String("internal_path"),
                T("随目录迁移", "Moves with folder"), null, data.Number("free") >= 0, true, write.String("root_id")));
            foreach (Record location in data.List("locations"))
            {
                body.Children.Add(Gap(7));
                string purpose = location.String("purpose");
                string role;
                switch (purpose)
                {
                    case "managed": role = T("保存库文件", "Library files"); break;
                    case "external": role = T("外部原件", "External originals"); break;
                    case "backup": role = T("备份", "Backups"); break;
                    case "cache": role = T("缓存", "Cache"); break;
                    default: role = T("工作目录", "Workspace folder"); break;
                }
                body.Children.Add(Location(location.String("name"), location.String("location"), role, location.String("id"),
                    location.Flag("online"), purpose == "managed", write.String("root_id")));
            }
            body.Children.Add(Gap(8));
            body.Children.Add(Text(T("备份与迁移","Backup and migration"),15,Black,true));
            body.Children.Add(Gap(6));
            var transfers=new StackPanel();
            transfers.Children.Add(Entry(T("备份目录","Back up folder"),T("生成 ZIP，外部原件需单独备份","Create a ZIP. Back up external originals separately."),"backup","storage-work-backup","storage-work-backup"));
            if (screen == "storage-work-backup") transfers.Children.Add(work);
            transfers.Children.Add(Rule());
            transfers.Children.Add(Entry(T("从备份恢复","Restore backup"),T("恢复到新目录，保留现有文件","Restore into a new folder without overwriting existing files."),"restore","storage-restore","storage-restore"));
            transfers.Children.Add(Rule());
            transfers.Children.Add(Entry(T("迁移目录","Move folder"),T("复制并校验，完成后原目录只读","Copy and verify. The original becomes read-only."),"migrate","storage-work-migrate","storage-work-migrate"));
            if (screen == "storage-work-migrate") transfers.Children.Add(work);
            body.Children.Add(Group(transfers)); body.Children.Add(Gap(8));
            body.Children.Add(Text(T("检查与清理","Maintenance"),15,Black,true));
            body.Children.Add(Gap(6));
            var checks = new StackPanel();
            checks.Children.Add(Entry(MaintenanceTitle("verify"),T("核对已保存文件的校验值","Compare files with their stored checksums."),"verify","storage-work-verify","storage-work-verify"));
            if (screen == "storage-work-verify") checks.Children.Add(work);
            checks.Children.Add(Rule());
            checks.Children.Add(Entry(MaintenanceTitle("cleanup"),T("先计算可释放空间，再确认清理","Review recoverable space before clearing."),"cleanup","storage-work-cleanup","storage-work-cleanup"));
            if (screen == "storage-work-cleanup") checks.Children.Add(work);
            body.Children.Add(Group(checks));
            return body;
        }

        FrameworkElement Location(string name, string path, string role, string id, bool online, bool writable, string active)
        {
            var row = Split(0, 0, 8);
            row.ColumnDefinitions[2].Width = GridLength.Auto;
            var details = new StackPanel();
            var summary = Text(role + " · " + (online ? T("可用", "Available") : T("离线", "Offline")), 12, online ? Muted : Attention);
            var title = new WrapPanel { Orientation = Orientation.Horizontal };
            var caption = Truncated(name,14,true);
            caption.Margin=new Thickness(0,0,8,0);
            title.SizeChanged+=delegate{caption.MaxWidth=Math.Max(1,title.ActualWidth-10);};
            title.Children.Add(caption);title.Children.Add(summary);
            details.Children.Add(title);
            details.Children.Add(Gap(3));
            details.Children.Add(Truncated(path.Length > 0 ? path : T("目录待定位", "Folder needs locating"), 13));

            row.Children.Add(details);
            FrameworkElement action = null;
            if (writable && (id ?? "") == active)
                action = Pill(T("默认写入", "Default for uploads"), Soft, Black, true);
            else if (writable && online)
                action = Button(T("设为默认写入", "Set as default"), "storage-default-" + (id ?? "internal"), () => {
                    Run(async () => {
                        await pipe.Request("storage-write", new { instance_id = Current.String("instance_id"), root_id = id });
                        await Refresh();
                        Report(T("已设为默认写入位置。", "Default write location updated."));
                    });
                });
            if (action != null)
            {
                action.HorizontalAlignment = HorizontalAlignment.Right; action.VerticalAlignment = VerticalAlignment.Center;
                Add(row, action, 0, 2);
            }
            return Group(Inset(row,6));
        }

        string formName = "", formArchive = "", formPath = "";
        bool formExternal;

        void ClearForm()
        {
            formName = formArchive = formPath = "";
            formExternal = false;
        }

        async Task ReturnTo(string parent, string outcome)
        {
            if (closed) return;
            ClearForm();
            screen = parent;
            await Refresh();
            Report(outcome);
        }

        FrameworkElement AddLocation()
        {
            var body = Body(T("添加存储位置", "Add storage location"));
            var form = new StackPanel();
            var fileStore = new RadioButton { Content = T("保存库文件", "Store library files"), FontSize = 15, IsChecked = !formExternal, Margin = new Thickness(0, 0, 0, 5) };
            var external = new RadioButton { Content = T("读取外部原件", "Read external originals"), FontSize = 15, IsChecked = formExternal, Margin = new Thickness(0, 10, 0, 5) };
            external.Checked += delegate { formExternal = true; };
            fileStore.Checked += delegate { formExternal = false; };
            form.Children.Add(fileStore);
            form.Children.Add(Text(T("选择一个空目录。可设为新上传文件的位置。", "Choose an empty folder. You can make it the default for uploads."), 13, Muted));
            form.Children.Add(external);
            form.Children.Add(Text(T("登记已有文件夹。原件继续保存在原处。", "Register an existing folder and keep the originals in place."), 13, Muted));
            form.Children.Add(Gap(15));
            var chosenPath = new TextBox { Height = 34, Text = formPath };
            Identify(chosenPath, "storage-path", T("目录", "Folder"));
            var select = Button(T("选择目录", "Choose folder"), "storage-pick", () => {
                var path = FolderDialog.Select(this, T("选择存储目录", "Choose storage folder"));
                if (path != null) chosenPath.Text = path;
            }, glyph: "chooser", iconFirst: true);
            form.Children.Add(PickerRow(chosenPath, select)); form.Children.Add(Gap(16));
            var cancel = Button(T("取消", "Cancel"), "storage-cancel", () => Navigate("storage"));
            var instance = Current.String("instance_id");
            var save = Button(T("添加", "Add"), "storage-save", () => Run(async () => {
                await pipe.Request("storage-add", new { instance_id = instance, path = formPath, purpose = formExternal ? "external" : "managed" });
                await ReturnTo("storage", T("已添加存储位置。", "Storage location added."));
            }), "blue");
            save.IsEnabled = !string.IsNullOrWhiteSpace(formPath);
            chosenPath.TextChanged += delegate { formPath = chosenPath.Text.Trim(); save.IsEnabled = formPath.Length > 0; };
            form.Children.Add(FormButtons(cancel, save));
            body.Children.Add(WrapCard(form));
            return body;
        }

        FrameworkElement LibraryTask(bool restoring)
        {
            string operation = restoring ? "restore-library" : "create-library";
            string title = restoring ? T("恢复为独立副本", "Restore as a separate copy") : T("新建目录", "New library");
            var body = Body(title);
            var form = new StackPanel();
            var input = new TextBox { Height = 34, MaxLength = 160, Margin = new Thickness(0, 4, 0, 12), Text = formName };
            var archive = new TextBox { Height = 34, Text = formArchive };
            if (formPath.Length == 0 && Current.Exists) formPath = Path.GetDirectoryName(Current.String("root")) ?? "";
            var folder = new TextBox { Height = 34, Text = formPath };
            Identify(input, "library-task-name", T("目录名称", "Library name"));
            Identify(folder, "library-task-parent", T("存放目录", "Destination"));
            Identify(archive, "library-task-zip", T("备份 ZIP", "Backup ZIP"));
            if (restoring)
            {
                var selectZip = Button(T("选择备份", "Choose backup"), "library-task-pick-zip", () => {
                    var file = new Microsoft.Win32.OpenFileDialog { Filter = T("ZIP 备份|*.zip", "ZIP backups|*.zip"), CheckFileExists = true };
                    if (file.ShowDialog(this) != true) return;
                    archive.Text = file.FileName;
                    if (input.Text.Length == 0) input.Text = Path.GetFileNameWithoutExtension(file.FileName) + T("-恢复副本", "-restored");
                });
                form.Children.Add(Text(T("整库备份 ZIP", "Full library backup ZIP"), 13, Muted));
                form.Children.Add(Gap(5));
                form.Children.Add(PickerRow(archive, selectZip)); form.Children.Add(Gap(12));
            }
            form.Children.Add(Text(T("目录名称", "Library name"), 13, Muted));
            form.Children.Add(input);
            form.Children.Add(Text(T("存放目录", "Destination folder"), 13, Muted));
            form.Children.Add(Gap(5));
            var selectFolder = Button(T("选择目录", "Choose folder"), "library-task-pick-parent", () => {
                var path = FolderDialog.Select(this, T("选择存放目录", "Choose destination folder"));
                if (path != null) folder.Text = path;
            });
            form.Children.Add(PickerRow(folder, selectFolder)); form.Children.Add(Gap(12));
            string parent = BackScreen();
            var cancel = Button(T("取消", "Cancel"), "library-task-cancel", () => Navigate(parent));
            var save = Button(restoring ? T("恢复", "Restore") : T("创建", "Create"), "library-task-submit", () => Run(async () => {
                Report(restoring ? T("正在核对备份并恢复文件…", "Verifying and restoring the backup…") : T("正在创建存储库…", "Creating the library…"));
                await pipe.Request(operation, new { name = formName, parent = formPath, archive = formArchive });
                Record job;
                do
                {
                    await Task.Delay(350);
                    if (closed) return;
                    job = await pipe.Request("library-job");
                } while (job.String("state") == "working");
                if (job.String("state") != "complete") throw new InvalidOperationException(job.String("error"));
                string outcome = job.String("warning");
                if (outcome.Length == 0)
                    outcome = (restoring ? T("已恢复副本 ", "Restored copy: ") : T("已创建存储库 ", "Created library: ")) + job.String("path");
                await ReturnTo("libraries", outcome);
            }), "blue");
            Action availability = () => {
                formName = input.Text; formPath = folder.Text.Trim(); formArchive = archive.Text.Trim();
                save.IsEnabled = !string.IsNullOrWhiteSpace(formName) && formPath.Length > 0 && (!restoring || formArchive.Length > 0);
            };
            input.TextChanged += delegate { availability(); };
            archive.TextChanged += delegate { availability(); };
            folder.TextChanged += delegate { availability(); };
            availability();
            save.IsDefault = true;
            form.Children.Add(FormButtons(cancel, save));
            body.Children.Add(WrapCard(form));
            input.Loaded += delegate { input.Focus(); };
            return body;
        }

        static StackPanel FormButtons(Button cancel, Button save)
        {
            var buttons = Row(); buttons.HorizontalAlignment = HorizontalAlignment.Right;
            buttons.Children.Add(cancel); buttons.Children.Add(Space(8)); buttons.Children.Add(save);
            return buttons;
        }

        static Grid PickerRow(TextBox field, Button pick)
        {
            return Pair(field,pick,8);
        }
    }
}
