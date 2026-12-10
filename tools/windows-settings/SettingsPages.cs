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
                content.Children.Add(Text(T("打开资料库后可应用网络设置。", "Open a library to configure network access."), 15));
                return content;
            }
            if (draft == null || draft.Identity != current.String("instance_id")) draft = new NetworkDraft(current);
            var currentCards = Split(0, 250, 16);
            currentCards.Children.Add(AddressCard(current));
            var identity = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            identity.Children.Add(Fact(T("资料库", "Library"), current.String("name")));
            identity.Children.Add(Gap(12));
            string guestAccess = !current.Flag("shared") ? T("仅本机", "Local only")
                : current.Flag("lan_browse") ? T("免密只读", "Read-only without a key") : T("需要访问密钥", "Access key required");
            identity.Children.Add(Fact(T("访客权限", "Guest access"), guestAccess));
            Add(currentCards, WrapCard(identity), 0, 2);
            content.Children.Add(currentCards); content.Children.Add(Gap(16));

            var form = new StackPanel();
            form.Children.Add(Text(T("访问配置", "Access configuration"), 17, Black, true));
            form.Children.Add(Gap(8));
            var lan = Toggle(T("允许局域网设备访问", "Allow local network access"),
                T("开启后，同一网络中的设备可连接这座资料库。", "Devices on this network can connect to this library."),
                "network-lan", draft.Shared, form);
            form.Children.Add(Rule());
            var guest = Toggle(T("允许免密浏览", "Allow browsing without a key"),
                T("访客可浏览和下载。写入需要授权。", "Guests can browse and download. Writing requires permission."),
                "network-guest", draft.Guest, form);
            form.Children.Add(Gap(10));
            var fields = Split(0, 160, 12);
            var addressField = new StackPanel();
            addressField.Children.Add(Text(T("监听地址", "Listen address"), 13, Muted));
            addressField.Children.Add(Gap(5));
            var addresses = snapshot.List("interfaces").ToArray();
            var address = new Button { Height = 38, Style = (Style) FindResource("Action"), HorizontalContentAlignment = HorizontalAlignment.Left };
            Identify(address, "network-adapter", T("选择监听地址", "Choose listen address"));
            var menu = Menu(address);
            var portField = new StackPanel();
            var label = Text(T("端口", "Port"), 13, Muted);
            portField.Children.Add(label); portField.Children.Add(Gap(5));
            var port = new TextBox { Text = draft.Port, Height = 38, MaxLength = 5 };
            Identify(port, "network-port", T("端口", "Port"));
            System.Windows.Automation.AutomationProperties.SetLabeledBy(port, label);
            portField.Children.Add(port);
            addressField.Children.Add(address);
            fields.Children.Add(addressField);
            Add(fields, portField, 0, 2);
            form.Children.Add(fields);
            content.Children.Add(WrapCard(form));
            content.Children.Add(Gap(15));

            var buttons = Row();
            buttons.HorizontalAlignment = HorizontalAlignment.Right;
            var note = Text("", 13, Muted);
            note.TextWrapping = TextWrapping.Wrap;
            var discard = Button(T("撤销草稿", "Discard changes"), "network-discard", () => {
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
                var addressContent = Row();
                string value = !draft.Shared ? "127.0.0.1" : selected == null ? T("选择监听地址", "Choose listen address") : NetworkName(selected);
                addressContent.Children.Add(Text(value, 14));
                if (draft.Shared && addresses.Length > 0)
                {
                    addressContent.Children.Add(Space(10));
                    addressContent.Children.Add(Symbol("chevron", 14, Black));
                }
                address.Content = addressContent;
                apply.IsEnabled = validPort && validAddress && draft.Changed(current);
                discard.IsEnabled = draft.Changed(current);
                note.Text = !validPort ? T("请输入 1 至 65535 之间的端口。", "Enter a port from 1 to 65535.")
                    : !validAddress ? T("请选择在线的局域网地址。", "Choose an available local network address.")
                    : apply.IsEnabled && (draft.Shared != current.Flag("shared") || (draft.Shared && draft.Host != current.String("bind")) || number != current.Integer("port"))
                    ? T("应用后会重新连接。使用旧地址的访客需要新地址。", "Applying will reconnect the service. Guests may need the new address.")
                    : "";
            };
            foreach (var item in addresses)
            {
                string ip = item.String("address");
                menu.Items.Add(MenuItem(NetworkName(item), () => { draft.Host = ip; update(); }));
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
            var details = new StackPanel { Margin = new Thickness(0, 9, 0, 9) };
            details.Children.Add(Text(name, 15, Black, true));
            var help = Text(description, 13, Muted);
            help.TextWrapping = TextWrapping.Wrap;
            details.Children.Add(help);
            row.Children.Add(details); Add(row, switchControl, 0, 2);
            owner.Children.Add(row);
            return switchControl;
        }

        FrameworkElement Storage(Record data)
        {
            var body = Body(T("存储设置", "Storage settings"));
            var write = data.Child("write");
            var primary = new StackPanel();
            primary.Children.Add(WithIcon(T("默认写入位置", "Default write location"), "disk", Blue));
            primary.Children.Add(Gap(11));
            primary.Children.Add(Truncated(write.String("path"), 15, true));
            primary.Children.Add(Gap(6));
            var help = Text(write.Flag("online")
                ? T("新上传的文件存到这里。已有文件继续从原位置读取。", "New uploads go here. Existing files stay in their original locations.")
                : T("此位置离线。连接原磁盘或选择其他写入位置后才能上传。", "This location is offline. Connect the drive or choose another write location to upload."),
                13, write.Flag("online") ? Muted : Attention);
            help.TextWrapping = TextWrapping.Wrap;
            primary.Children.Add(help);
            body.Children.Add(WrapCard(primary)); body.Children.Add(Gap(19));

            var row = Split(0, 192, 10);
            row.Children.Add(Text(T("存储位置", "Storage locations"), 18, Black, true));
            var add = Button(T("添加位置", "Add location"), "storage-add", AddLocation, "black", glyph: "folder", iconFirst: true);
            add.HorizontalAlignment = HorizontalAlignment.Right; Add(row, add, 0, 2);
            body.Children.Add(row); body.Children.Add(Gap(9));
            body.Children.Add(Location(T("资料库内置存储", "Storage inside the library"), data.String("internal_path"),
                T("跟随资料库", "Part of the library"), null, data.Number("free") >= 0, true, write.String("root_id")));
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
            return body;
        }

        FrameworkElement Location(string name, string path, string role, string id, bool online, bool writable, string active)
        {
            var row = Split(0, 195, 12);
            var details = new StackPanel();
            details.Children.Add(Truncated(name, 15, true));
            details.Children.Add(Gap(3));
            details.Children.Add(Truncated(path.Length > 0 ? path : T("目录待定位", "Folder needs locating"), 13));
            details.Children.Add(Gap(3));
            details.Children.Add(Text(role + " · " + (online ? T("可用", "Available") : T("离线", "Offline")), 12, online ? Muted : Attention));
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
            return WrapCard(row);
        }

        void AddLocation()
        {
            var popup = new Window
            {
                Owner = this, Title = T("添加存储位置", "Add storage location"),
                WindowStartupLocation = WindowStartupLocation.CenterOwner, SizeToContent = SizeToContent.Height,
                Width = 500, ResizeMode = ResizeMode.NoResize, Background = White, Icon = Icon, FontFamily = FontFamily, ShowInTaskbar = false
            };
            using (var stream = Resource("Theme.xaml"))
                popup.Resources.MergedDictionaries.Add((ResourceDictionary) System.Windows.Markup.XamlReader.Load(stream));
            var form = new StackPanel { Margin = new Thickness(24) };
            popup.Content = form;
            var fileStore = new RadioButton { Content = T("保存库文件", "Store library files"), FontSize = 15, IsChecked = true, Margin = new Thickness(0, 0, 0, 5) };
            var external = new RadioButton { Content = T("读取外部原件", "Read external originals"), FontSize = 15, Margin = new Thickness(0, 10, 0, 5) };
            form.Children.Add(fileStore);
            form.Children.Add(Text(T("选择一个空目录。可设为新上传文件的位置。", "Choose an empty folder. You can make it the default for uploads."), 13, Muted));
            form.Children.Add(external);
            form.Children.Add(Text(T("登记已有文件夹。原件继续保存在原处。", "Register an existing folder and keep the originals in place."), 13, Muted));
            form.Children.Add(Gap(15));
            var chosenPath = new TextBox { IsReadOnly = true, Height = 38 };
            Identify(chosenPath, "storage-path", T("目录", "Folder"));
            var select = Button(T("选择目录", "Choose folder"), "storage-pick", () => {
                var path = FolderDialog.Select(popup, T("选择存储目录", "Choose storage folder"));
                if (path != null) chosenPath.Text = path;
            }, glyph: "chooser", iconFirst: true);
            var pathRow = Split(0, 150, 8);
            pathRow.Children.Add(chosenPath); Add(pathRow, select, 0, 2);
            form.Children.Add(pathRow); form.Children.Add(Gap(12));
            var error = Text("", 13, Attention);
            error.TextWrapping = TextWrapping.Wrap;
            form.Children.Add(error);
            var cancel = Button(T("取消", "Cancel"), "storage-cancel", popup.Close);
            cancel.IsCancel = true;
            Button save = null;
            var busy = false;
            save = Button(T("添加", "Add"), "storage-save", async () => {
                busy = true; form.IsEnabled = false; error.Text = "";
                try
                {
                    await pipe.Request("storage-add", new { instance_id = Current.String("instance_id"), path = chosenPath.Text,
                        purpose = fileStore.IsChecked == true ? "managed" : "external" });
                    busy = false; popup.DialogResult = true;
                }
                catch (Exception failure)
                {
                    busy = false; form.IsEnabled = true; error.Text = failure.Message;
                }
            }, "blue");
            popup.Closing += delegate(object sender, System.ComponentModel.CancelEventArgs args) { args.Cancel = busy; };
            save.IsEnabled = false;
            chosenPath.TextChanged += delegate { save.IsEnabled = chosenPath.Text.Length > 0; };
            var buttons = Row(); buttons.HorizontalAlignment = HorizontalAlignment.Right;
            buttons.Children.Add(cancel); buttons.Children.Add(Space(8)); buttons.Children.Add(save);
            form.Children.Add(buttons);
            if (popup.ShowDialog() == true) Run(async () => { await Refresh(); Report(T("已添加存储位置。", "Storage location added.")); });
        }

        void LibraryTask(string operation)
        {
            bool restoring = operation == "restore-library";
            string title = restoring ? T("恢复为独立副本", "Restore as a separate copy") : T("新建资料库", "Create library");
            var popup = new Window
            {
                Owner = this, Title = title, WindowStartupLocation = WindowStartupLocation.CenterOwner,
                SizeToContent = SizeToContent.Height, Width = 520, ResizeMode = ResizeMode.NoResize,
                Background = White, Icon = Icon, FontFamily = FontFamily, ShowInTaskbar = false
            };
            using (var stream = Resource("Theme.xaml"))
                popup.Resources.MergedDictionaries.Add((ResourceDictionary) System.Windows.Markup.XamlReader.Load(stream));
            var form = new StackPanel { Margin = new Thickness(24) };
            popup.Content = form;
            form.Children.Add(Text(title, 20, Black, true)); form.Children.Add(Gap(13));
            var input = new TextBox { Height = 38, MaxLength = 160, Margin = new Thickness(0, 4, 0, 12) };
            var archive = new TextBox { Height = 38 };
            var folder = new TextBox { IsReadOnly = true, Height = 38 };
            Identify(input, "library-task-name", T("资料库名称", "Library name"));
            Identify(folder, "library-task-parent", T("存放目录", "Destination"));
            Identify(archive, "library-task-zip", T("备份 ZIP", "Backup ZIP"));
            if (Current.Exists) folder.Text = Path.GetDirectoryName(Current.String("root"));
            if (restoring)
            {
                var selectZip = Button(T("选择备份", "Choose backup"), "library-task-pick-zip", () => {
                    var file = new Microsoft.Win32.OpenFileDialog { Filter = T("ZIP 备份|*.zip", "ZIP backups|*.zip"), CheckFileExists = true };
                    if (file.ShowDialog(popup) != true) return;
                    archive.Text = file.FileName;
                    if (input.Text.Length == 0) input.Text = Path.GetFileNameWithoutExtension(file.FileName) + T("-恢复副本", "-restored");
                });
                form.Children.Add(Text(T("整库备份 ZIP", "Full library backup ZIP"), 13, Muted));
                form.Children.Add(Gap(5));
                form.Children.Add(PickerRow(archive, selectZip)); form.Children.Add(Gap(12));
            }
            form.Children.Add(Text(T("资料库名称", "Library name"), 13, Muted));
            form.Children.Add(input);
            form.Children.Add(Text(T("存放目录", "Destination folder"), 13, Muted));
            form.Children.Add(Gap(5));
            var selectFolder = Button(T("选择目录", "Choose folder"), "library-task-pick-parent", () => {
                var path = FolderDialog.Select(popup, T("选择存放目录", "Choose destination folder"));
                if (path != null) folder.Text = path;
            });
            form.Children.Add(PickerRow(folder, selectFolder)); form.Children.Add(Gap(12));
            var error = Text("", 13, Attention); error.TextWrapping = TextWrapping.Wrap;
            form.Children.Add(error); form.Children.Add(Gap(8));
            var cancel = Button(T("取消", "Cancel"), "library-task-cancel", popup.Close);
            cancel.IsCancel = true;
            bool busy = false;
            string outcome = "";
            Button save = Button(restoring ? T("恢复", "Restore") : T("创建", "Create"), "library-task-submit", async () => {
                busy = true; form.IsEnabled = false;
                error.Text = restoring ? T("正在核对备份并恢复文件…", "Verifying and restoring the backup…") : T("正在创建资料库…", "Creating the library…");
                try
                {
                    await pipe.Request(operation, new { name = input.Text, parent = folder.Text, archive = archive.Text.Trim() });
                    Record job;
                    do
                    {
                        await Task.Delay(240);
                        job = await pipe.Request("library-job");
                    } while (job.String("state") == "working");
                    if (job.String("state") != "complete") throw new InvalidOperationException(job.String("error"));
                    outcome = job.String("warning");
                    if (outcome.Length == 0)
                        outcome = (restoring ? T("已恢复副本 ", "Restored copy: ") : T("已创建资料库 ", "Created library: ")) + job.String("path");
                    busy = false; popup.DialogResult = true;
                }
                catch (Exception failure)
                {
                    busy = false; form.IsEnabled = true; error.Text = failure.Message;
                }
            }, "blue");
            popup.Closing += delegate(object sender, System.ComponentModel.CancelEventArgs args) { args.Cancel = busy; };
            save.IsDefault = true;
            var buttons = Row(); buttons.HorizontalAlignment = HorizontalAlignment.Right;
            buttons.Children.Add(cancel); buttons.Children.Add(Space(8)); buttons.Children.Add(save);
            form.Children.Add(buttons);
            popup.Loaded += delegate { input.Focus(); };
            if (popup.ShowDialog() == true) Run(async () => { await Refresh(); Report(outcome); });
        }

        static Grid PickerRow(TextBox field, Button pick)
        {
            var row = Split(0, 140, 8);
            row.Children.Add(field);
            Add(row, pick, 0, 2);
            return row;
        }
    }
}
