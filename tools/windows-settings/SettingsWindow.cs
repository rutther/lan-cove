using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;

namespace LanCoveSettings
{
    static class Program
    {
        [STAThread]
        static void Main(string[] args)
        {
            if (args.Length < 1 || args.Length > 2 || args[0] != "--private-pipe") return;
            var app = new Application();
            using (var pipe = new WorkspacePipe(app.Dispatcher))
                app.Run(new SettingsWindow(pipe, args.Length == 2 && (args[1] == "updates" || args[1] == "libraries") ? args[1] : "home"));
        }
    }

    sealed partial class SettingsWindow : Window
    {
        static readonly Assembly ResourcesAssembly = typeof(SettingsWindow).Assembly;
        static readonly FontFamily Mono = new FontFamily("Cascadia Mono, Consolas");
        static readonly Brush Muted = Paint("#535353"), Soft = Paint("#F3F5F7"), Attention = Paint("#9B3500");
        readonly WorkspacePipe pipe;
        readonly Grid shell = new Grid();
        readonly ContentControl page = new ContentControl { HorizontalContentAlignment = HorizontalAlignment.Stretch };
        readonly DockPanel header = new DockPanel();
        readonly TextBlock status = Text("", 13);
        Record snapshot = new Record(null);
        string screen = "home";
        bool english, working, closed;

        public SettingsWindow(WorkspacePipe pipe, string initialPage)
        {
            this.pipe = pipe;
            screen = initialPage;
            english = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "en";
            Title = T("览库 · 设置", "LAN-COVE settings");
            Width = 1027; Height = 805; MinWidth = 760; MinHeight = 540;
            MaxHeight = SystemParameters.WorkArea.Height;
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = White;
            FontFamily = new FontFamily("Segoe UI, Microsoft YaHei UI");
            FontSize = 14;
            UseLayoutRounding = SnapsToDevicePixels = true;
            using (var stream = Resource("Theme.xaml"))
                Resources.MergedDictionaries.Add((ResourceDictionary) XamlReader.Load(stream));

            var frame = new DockPanel();
            Content = frame;
            var top = new Border { Child = header, BorderBrush = Hairline, BorderThickness = new Thickness(0, 0, 0, 1), Padding = new Thickness(20, 6, 20, 6) };
            DockPanel.SetDock(top, Dock.Top);
            frame.Children.Add(top);
            status.TextWrapping = TextWrapping.Wrap;
            System.Windows.Automation.AutomationProperties.SetLiveSetting(status, System.Windows.Automation.AutomationLiveSetting.Polite);
            var footer = new Border { Child = status, BorderBrush = Hairline, BorderThickness = new Thickness(0, 1, 0, 0), Padding = new Thickness(30, 9, 30, 9) };
            DockPanel.SetDock(footer, Dock.Bottom);
            frame.Children.Add(footer);
            shell.Children.Add(page);
            frame.Children.Add(shell);
            UpdateHeader();
            page.Content = new Border { Padding = new Thickness(32), Child = Text(T("正在读取存储库…", "Reading libraries…"), 15) };
            Loaded += delegate { Run(Refresh); };
            Closed += delegate { closed = true; StopPagePolling(); };
            pipe.Disconnected += delegate { if (!closed) Close(); };
            pipe.Activate += delegate(string destination) {
                if (WindowState == WindowState.Minimized) WindowState = WindowState.Normal;
                Activate();
                if (!working && (destination == "updates" || destination == "libraries") && destination != screen) Navigate(destination);
                else if (!working && screen == "home") Run(Refresh);
            };
            PreviewKeyDown += delegate(object sender, KeyEventArgs args) {
                if (args.Key == Key.Escape && !working && screen != "home") {
                    args.Handled = true;
                    Navigate(BackScreen());
                }
            };
        }

        string T(string zh, string en) { return english ? en : zh; }
        Record Current { get { return snapshot.Child("current"); } }

        void UpdateHeader()
        {
            Title = T("览库 · 设置", "LAN-COVE settings");
            header.Children.Clear();
            var languageButton = Button(english ? "EN" : "简中", "language",
                delegate { }, "outline", glyph: "globe", iconFirst: true, height: 34);
            Identify(languageButton, "language", T("切换语言", "Change language"));
            var menu = Menu(languageButton, true);
            menu.Items.Add(MenuItem("简体中文", () => SetLanguage("zh-CN")));
            menu.Items.Add(MenuItem("English", () => SetLanguage("en")));
            DockPanel.SetDock(languageButton, Dock.Right); header.Children.Add(languageButton);
            var brand = Row();
            var icon = new Image { Source = ImageResource("Icon.png"), Width = 23, Height = 23, Margin = new Thickness(0, 0, 9, 0) };
            brand.Children.Add(icon);
            brand.Children.Add(Text(T("览库", "LAN-COVE"), 15, Black, true));
            if (snapshot.String("version").Length > 0) {
                brand.Children.Add(Space(11));
                var commit = snapshot.String("build_commit");
                brand.Children.Add(Text("v" + snapshot.String("version") + " " + snapshot.String("revision") + " · #" + snapshot.String("build_number")
                    + (commit.Length >= 8 ? " · " + commit.Substring(0,8) : ""), 12, Muted));
            }
            header.Children.Add(brand);
        }

        ContextMenu Menu(Button button, bool alignRight = false)
        {
            var menu = new ContextMenu { PlacementTarget = button, MinWidth = Math.Max(button.ActualWidth, 148),
                Padding = new Thickness(4), Background = White, BorderBrush = Line,
                Placement = System.Windows.Controls.Primitives.PlacementMode.Custom };
            menu.CustomPopupPlacementCallback = (size, target, offset) => new[] {
                new System.Windows.Controls.Primitives.CustomPopupPlacement(
                    new Point(alignRight ? target.Width - size.Width : 0, target.Height + 3),
                    System.Windows.Controls.Primitives.PopupPrimaryAxis.Vertical)
            };
            button.ContextMenu = menu;
            button.Click += delegate { menu.IsOpen = true; };
            return menu;
        }

        static MenuItem MenuItem(string name, Action action)
        {
            var item = new MenuItem { Header = name, Padding = new Thickness(10, 8, 12, 8) };
            item.Click += delegate { action(); };
            return item;
        }

        void SetLanguage(string language)
        {
            Run(async () => {
                ChangeSnapshot(await pipe.Request("language", new { language = language }));
                if (screen == "libraries") await Refresh(); else await Render();
            });
        }

        async Task Refresh()
        {
            ChangeSnapshot(await pipe.Request("snapshot", new { library_counts = screen == "libraries" }));
            await Render();
        }

        void ChangeSnapshot(Record value)
        {
            snapshot = value;
            string language = value.String("language");
            if (language.Length > 0) english = language == "en";
            UpdateHeader();
        }

        async void Run(Func<Task> action)
        {
            if (closed || working) return;
            working = true;
            shell.IsEnabled = header.IsEnabled = false;
            Report("");
            try { await action(); }
            catch (Exception error) { if (!closed) Report(error.Message, true); }
            finally
            {
                working = false;
                if (!closed) shell.IsEnabled = header.IsEnabled = true;
            }
        }

        void Report(string message, bool error = false)
        {
            status.Text = message;
            status.Foreground = error ? Attention : Muted;
        }

        void Navigate(string destination)
        {
            if (destination != screen) ClearForm();
            Run(async () => {
                string previous = screen;
                screen = destination;
                try
                {
                    await Refresh();
                    if (previous == "network" && destination != previous && draft != null && draft.Changed(Current))
                        Report(T("网络草稿已保留，尚未应用。", "Network changes were kept as a draft."));
                }
                catch { screen = previous; throw; }
            });
        }

        async Task Render()
        {
            StopPagePolling();
            FrameworkElement content;
            switch (screen)
            {
                case "libraries": content = Libraries(); break;
                case "network": content = Network(); break;
                case "storage": content = Storage(await pipe.Request("storage", new { instance_id = Current.String("instance_id") })); break;
                case "storage-add": content = AddLocation(); break;
                case "create-library": content = LibraryTask(false); break;
                case "restore-library": content = LibraryTask(true); break;
                case "storage-restore": content = LibraryTask(true); break;
                case "modeling": content = await ModelingPage(); break;
                case "updates": content = await UpdatePage(); break;
                default:
                    content = screen.StartsWith("storage-work-", StringComparison.Ordinal)
                        ? await MaintenancePage(screen.Substring("storage-work-".Length)) : Home();
                    break;
            }
            page.Content = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled, Content = content };
            if (snapshot.String("warning").Length > 0) Report(snapshot.String("warning"), true);
        }

        string BackScreen()
        {
            switch (screen)
            {
                case "create-library":
                case "restore-library": return "libraries";
                case "storage-add":
                case "storage-restore": return "storage";
                default: return screen.StartsWith("storage-work-", StringComparison.Ordinal) ? "storage" : "home";
            }
        }

        StackPanel Body(string title = null)
        {
            var content = new StackPanel { Margin = new Thickness(30, 26, 30, 26), MaxWidth = 1180 };
            if (title != null)
            {
                var line = Row();
                string parent = BackScreen();
                line.Children.Add(Button(parent == "home" ? T("首页", "Home") : T("返回", "Back"),
                    "home-back", () => Navigate(parent), "outline", glyph: "back", iconFirst: true, height: 36));
                line.Children.Add(Space(16));
                line.Children.Add(Text(title, 23, Black, true));
                content.Children.Add(line); content.Children.Add(Gap(18));
            }
            return content;
        }

        FrameworkElement Home()
        {
            var content = Body();
            var current = Current;
            var top = Box(White, 15, 22, Hairline);
            var details = new StackPanel();
            details.Children.Add(WithIcon(T("文件目录", "Folders"), "folder", Blue));
            var directories = snapshot.List("libraries").ToList();
            foreach (var directory in directories.Take(3))
            {
                details.Children.Add(Gap(9));
                details.Children.Add(Truncated(directory.String("name"), 15, true));
                details.Children.Add(Truncated(directory.String("root"), 13));
            }
            details.Children.Add(Gap(12));
            details.Children.Add(Button(T("管理目录", "Manage folders") + " (" + directories.Count + ")", "library-list", () => Navigate("libraries"), "black", glyph: "chooser", iconFirst: true));
            if (current.Exists)
            {
                var columns = Split(0, 302, 22);
                columns.Children.Add(details);
                var open = Button(T("打开览库", "Open LAN-COVE"), "open-browser", () => Run(async () => {
                    await pipe.Request("open-browser", new { instance_id = current.String("instance_id") });
                }), "white", glyph: "external", height: 36);
                Add(columns, AddressCard(current, open), 0, 2);
                top.Child = columns;
            }
            else top.Child = details;
            content.Children.Add(top);
            content.Children.Add(Gap(16));
            if (current.Exists)
            {
                var secondary = Split(0, 0, 16);
                var net = Card(T("网络", "Network"), "globe");
                var netDetails = Split(0, 100, 6);
                netDetails.Children.Add(Fact(T("访问范围", "Access"), Access(current)));
                Add(netDetails, Fact(T("端口", "Port"), current.Integer("port").ToString()), 0, 2);
                net.Children.Add(netDetails); net.Children.Add(Gap(20));
                net.Children.Add(Button(T("网络设置", "Network settings"), "go-network", () => Navigate("network"), "black", glyph: "arrow"));
                var disk = Card(T("存储", "Storage"), "disk");
                var write = current.Child("write");
                disk.Children.Add(Fact(T("已登记位置", "Registered locations"), (1 + current.Integer("additional_locations")).ToString()));
                disk.Children.Add(Gap(20));
                disk.Children.Add(Button(T("存储设置", "Storage settings"), "go-storage", () => Navigate("storage"), "black", glyph: "arrow"));
                if (!write.Flag("online")) Report(T("默认写入位置离线。", "The default write location is offline."), true);
                secondary.Children.Add(WrapCard(net)); Add(secondary, WrapCard(disk), 0, 2);
                content.Children.Add(secondary); content.Children.Add(Gap(16));
            }
            var updater = Box(White, 15, 20, Hairline);
            var updateGrid = Split(0, 136, 10);
            var update = new StackPanel();
            update.Children.Add(WithIcon(T("软件更新", "Software updates"), "refresh", Blue));
            update.Children.Add(Gap(5));
            update.Children.Add(Text(T("当前版本 ", "Installed version ") + snapshot.String("version"), 13, Muted));
            updateGrid.Children.Add(update);
            var check = Button(T("查看更新", "View updates"), "update-open", () => Navigate("updates"), "blue", glyph: "arrow");
            check.HorizontalAlignment = HorizontalAlignment.Right;
            Add(updateGrid, check, 0, 2);
            updater.Child = updateGrid;
            var modules = Split(0, 0, 16);
            var modeling = Box(White, 15, 20, Hairline);
            var row = Split(0, 120, 8);
            var title = new StackPanel();
            title.Children.Add(WithIcon(T("三维建模", "3D modeling"), "cube", Blue));
            title.Children.Add(Gap(5));
            title.Children.Add(Text(T("独立 Blender 组件", "Private Blender"), 13, Muted));
            row.Children.Add(title);
            var manage = Button(T("管理组件", "Manage"), "model-open", () => Navigate("modeling"), "outline", glyph: "arrow");
            manage.HorizontalAlignment = HorizontalAlignment.Right;
            Add(row, manage, 0, 2);
            modeling.Child = row;
            modules.Children.Add(modeling);
            Add(modules, updater, 0, 2);
            content.Children.Add(modules);
            return content;
        }

        StackPanel Card(string title, string glyph)
        {
            var content = new StackPanel();
            content.Children.Add(WithIcon(title, glyph, Black));
            content.Children.Add(Gap(14));
            return content;
        }

        Border WrapCard(UIElement content)
        {
            var box = Box(White, 15, 20, Hairline);
            box.Child = content;
            return box;
        }

        string Access(Record current) { return current.Flag("shared") ? T("局域网共享", "Local network") : T("仅本机访问", "This computer only"); }

        Border AddressCard(Record current, Button open = null)
        {
            var box = Box(Blue, 13, 16);
            var details = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            details.Children.Add(Pill(Access(current), White, Black, true));
            details.Children.Add(Gap(9));
            details.Children.Add(Text(current.Flag("shared") ? T("局域网地址", "Local network address") : T("本机地址", "Local address"), 13, White, true));
            details.Children.Add(Gap(3));
            var address = MonoText(current.String("address"), 15, White);
            address.TextWrapping = TextWrapping.Wrap;
            details.Children.Add(address);
            details.Children.Add(Gap(12));
            var actions = Row();
            if (open != null) { actions.Children.Add(open); actions.Children.Add(Space(6)); }
            actions.Children.Add(Button(T("复制地址", "Copy address"), "copy-address", () => {
                try { Clipboard.SetText(current.String("address")); Report(T("已复制访问地址。", "Address copied.")); }
                catch (System.Runtime.InteropServices.ExternalException) { Report(T("无法访问剪贴板。请重试。", "Could not access the clipboard. Try again."), true); }
            }, "inverse", glyph: "copy", iconFirst: true, height: 36));
            details.Children.Add(actions);
            box.Child = details;
            return box;
        }

        FrameworkElement Libraries()
        {
            var content = Body(T("文件目录", "Folders"));
            var actions = new WrapPanel();
            actions.Children.Add(Button(T("添加已有目录", "Add an existing folder"), "library-other", () => ChooseLibrary(), "black", glyph: "chooser", iconFirst: true));
            var create = Button(T("新建存储库", "Create library"), "library-create", () => Navigate("create-library"), glyph: "folder", iconFirst: true);
            var restore = Button(T("从备份恢复", "Restore backup"), "library-restore", () => Navigate("restore-library"), glyph: "restore", iconFirst: true);
            create.Margin = restore.Margin = new Thickness(8, 0, 0, 0);
            actions.Children.Add(create);
            actions.Children.Add(restore);
            content.Children.Add(actions); content.Children.Add(Gap(20));
            var records = snapshot.List("libraries").ToArray();
            if (records.Length == 0) content.Children.Add(Text(T("还没有已保存的存储库。", "No saved libraries yet."), 14, Muted));
            foreach (Record saved in records)
            {
                var selected = saved;
                string path = saved.String("root");
                string id = saved.String("instance_id");
                var row = Split(0, 150, 12);
                var label = new StackPanel();
                label.Children.Add(Truncated(saved.String("name"), 17, true));
                label.Children.Add(Gap(4));
                label.Children.Add(Truncated(path.Length > 0 ? path : T("目录待定位", "Folder needs locating"), 13));
                if (saved.Number("scene_count") >= 0)
                {
                    label.Children.Add(Gap(4));
                    label.Children.Add(Text(string.Format(T("{0} 项资产 · {1} 个场景", "Assets: {0} · Scenes: {1}"),
                        saved.Number("asset_count"), saved.Number("scene_count")), 13, Muted));
                }
                if (!saved.Flag("current") && !saved.Flag("available"))
                {
                    label.Children.Add(Gap(4));
                    label.Children.Add(Text(path.Length == 0 ? T("需要确认位置", "Folder needed") : T("目录离线或无法访问", "Folder unavailable"), 12, Attention));
                }
                row.Children.Add(label);
                FrameworkElement action;
                if (path.Length == 0 || !saved.Flag("available"))
                    action = Button(T("定位目录", "Locate folder"), "locate-" + id, () => ChooseLibrary(selected));
                else action = Button(T("浏览目录", "Browse folder"), "browse-" + saved.String("key"), () => Run(async () => {
                    await pipe.Request("browse-directory", new { key = selected.String("key") });
                }));
                action.HorizontalAlignment = HorizontalAlignment.Right;
                var controls = new StackPanel { HorizontalAlignment = HorizontalAlignment.Right };
                controls.Children.Add(action);
                if (!saved.Flag("current") && path.Length > 0)
                {
                    controls.Children.Add(Gap(4));
                    controls.Children.Add(Button(T("移除登记", "Unregister folder"), "forget-" + saved.String("key"), () => Run(async () => {
                        await pipe.Request("forget-directory", new { key = selected.String("key") });
                        await Refresh();
                        Report(T("已移除目录登记，文件仍在原位置。", "Folder unregistered. Files remain in place."));
                    })));
                }
                Add(row, controls, 0, 2);
                content.Children.Add(WrapCard(row)); content.Children.Add(Gap(8));
            }
            return content;
        }

        void ChooseLibrary(Record expected = null)
        {
            var folder = FolderDialog.Select(this, T("选择包含 library.sqlite3 的存储库目录", "Choose a library folder that contains library.sqlite3"));
            if (folder != null) Run(async () => {
                await pipe.Request("register-directory", new { path = folder, instance_id = expected == null ? "" : expected.String("instance_id"), previous_path = expected == null ? "" : expected.String("root") });
                await Refresh();
            });
        }

        void OpenLibrary(string folder, string id)
        {
            Run(async () => {
                ChangeSnapshot(await pipe.Request("open-library", new { path = folder, instance_id = id }));
                screen = "home"; await Render();
                Report(T("已打开 ", "Opened ") + Current.String("name"));
            });
        }
    }
}
