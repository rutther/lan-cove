using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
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
        static readonly Brush Muted = Paint("#526883"), Soft = Paint("#EAF3FF"), Attention = Paint("#9B3500");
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
            FitDisplay(VisualTreeHelper.GetDpi(this).DpiScaleX, true);
            SourceInitialized += delegate {
                FitDisplay(VisualTreeHelper.GetDpi(this).DpiScaleX, true);
                var source = PresentationSource.FromVisual(this) as HwndSource;
                if (source != null) source.AddHook(DriveChange);
            };
            DpiChanged += (sender, args) => FitDisplay(args.NewDpi.DpiScaleX, false);
            WindowStartupLocation = WindowStartupLocation.CenterScreen;
            Background = White;
            FontFamily = new FontFamily("Segoe UI, Microsoft YaHei UI, Microsoft YaHei");
            FontSize = 13;
            UseLayoutRounding = SnapsToDevicePixels = true;
            using (var stream = Resource("Theme.xaml"))
                Resources.MergedDictionaries.Add((ResourceDictionary) XamlReader.Load(stream));

            var frame = new DockPanel { Background = Paint("#F5F8FC") };
            Content = frame;
            var top = new Border { Child = header, Background = White, BorderBrush = Hairline, BorderThickness = new Thickness(0, 0, 0, 1), Padding = new Thickness(16, 8, 16, 8) };
            DockPanel.SetDock(top, Dock.Top);
            frame.Children.Add(top);
            status.TextWrapping = TextWrapping.Wrap;
            System.Windows.Automation.AutomationProperties.SetLiveSetting(status, System.Windows.Automation.AutomationLiveSetting.Polite);
            var footer = new Border { Child = status, BorderBrush = Hairline, BorderThickness = new Thickness(0, 1, 0, 0), Padding = new Thickness(30, 9, 30, 9) };
            DockPanel.SetDock(footer, Dock.Bottom);
            footer.Visibility = Visibility.Collapsed;
            status.MaxHeight = 68;
            status.TextTrimming = TextTrimming.CharacterEllipsis;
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

        void FitDisplay(double scale, bool initial)
        {
            var area = SystemParameters.WorkArea;
            MinWidth = MinHeight = 0;
            MaxWidth = Math.Min(Math.Floor(1080 / scale), Math.Max(1, area.Width - 20));
            MaxHeight = Math.Max(1, area.Height - 20);
            MinWidth = Math.Min(MaxWidth, Math.Min(398, Math.Floor(720 / scale)));
            MinHeight = Math.Min(MaxHeight, 300);
            if (initial)
            {
                Width = Math.Min(MaxWidth, Math.Floor(720 / scale));
                Height = Math.Min(MaxHeight, Math.Floor(720 / scale));
            }
        }

        string T(string zh, string en) { return english ? en : zh; }
        Record Current { get { return snapshot.Child("current"); } }

        void UpdateHeader()
        {
            Title = T("览库 · 设置", "LAN-COVE settings");
            header.Children.Clear();
            var languageButton = Button(english ? "EN" : "简中", "language",
                delegate { }, "outline", glyph: "globe", iconFirst: true, height: 30);
            Identify(languageButton, "language", T("切换语言", "Change language"));
            var menu = Menu(languageButton, true);
            menu.Items.Add(MenuItem("简体中文", () => SetLanguage("zh-CN")));
            menu.Items.Add(MenuItem("English", () => SetLanguage("en")));
            ((MenuItem)menu.Items[english ? 1 : 0]).IsChecked = true;
            DockPanel.SetDock(languageButton, Dock.Right); header.Children.Add(languageButton);
            var brand = Row();
            DockPanel.SetDock(brand, Dock.Left);
            var icon = new Image { Source = ImageResource("Icon.png"), Width = 23, Height = 23, Margin = new Thickness(0, 0, 9, 0) };
            brand.Children.Add(icon);
            brand.Children.Add(Text(T("览库", "LAN-COVE"), 15, Black, true));
            if (screen=="home" && snapshot.String("version").Length > 0) {
                brand.Children.Add(Space(11));
                var version = Text("v" + snapshot.String("version") + " " + snapshot.String("revision") + " · #" + snapshot.String("build_number"), 12, Muted);
                version.ToolTip = snapshot.String("revision") + "  " + snapshot.String("build_commit");
                brand.Children.Add(version);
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
                    System.Windows.Controls.Primitives.PopupPrimaryAxis.Horizontal),
                new System.Windows.Controls.Primitives.CustomPopupPlacement(
                    new Point(alignRight ? target.Width - size.Width : 0, -size.Height - 3),
                    System.Windows.Controls.Primitives.PopupPrimaryAxis.Horizontal)
            };
            menu.Style = (Style)FindResource("DropList");
            menu.ItemContainerStyle = (Style)FindResource("DropOption");
            menu.MaxHeight = 240;
            menu.Opened += delegate { menu.Focus(); };
            menu.Closed += delegate { if (button.IsLoaded) button.Focus(); };
            button.SizeChanged += delegate { menu.Width = alignRight ? 154 : button.ActualWidth; };
            button.PreviewKeyDown += (sender, args) => {
                if (args.Key == Key.Down || args.Key == Key.F4) { args.Handled = true; menu.IsOpen = true; }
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

        int driveChange;
        IntPtr DriveChange(IntPtr hwnd, int message, IntPtr wParam, IntPtr lParam, ref bool handled)
        {
            // WM_DEVICECHANGE, DBT_DEVICEARRIVAL or DBT_DEVICEREMOVECOMPLETE.
            if (message == 0x219 && lParam != IntPtr.Zero && (wParam.ToInt64() == 0x8000 || wParam.ToInt64() == 0x8004))
                RefreshDrives(++driveChange);
            return IntPtr.Zero;
        }

        async void RefreshDrives(int request)
        {
            await Task.Delay(800);
            if (!closed && request == driveChange && !working && (screen == "home" || screen == "libraries"))
                Run(Refresh);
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
            ((Border)status.Parent).Visibility = string.IsNullOrEmpty(message) ? Visibility.Collapsed : Visibility.Visible;
            status.ToolTip = status.Text = message;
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
            page.Content = new ScrollViewer { Focusable = false, VerticalScrollBarVisibility = ScrollBarVisibility.Auto, HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled, Content = content };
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
            var content = new StackPanel { Margin = new Thickness(16, 12, 16, 14) };
            if (title != null)
            {
                string parent = BackScreen();
                var back = Button(parent == "home" ? T("首页", "Home") : T("返回", "Back"),
                    "home-back", () => Navigate(parent), "outline", glyph: "back", iconFirst: true, height: 30);
                var line = new DockPanel();
                line.Children.Add(back);
                line.Children.Add(Space(13));
                line.Children.Add(Text(title, 16));
                content.Children.Add(line);
                content.Children.Add(Gap(12));
            }
            return content;
        }

        static bool Online(Record item) { return item.Flag("available") || item.Flag("current"); }

        static Grid Pair(UIElement left, UIElement right, int gap = 10)
        {
            var grid = Split(0, 0, gap);
            grid.ColumnDefinitions[2].Width = GridLength.Auto;
            grid.Children.Add(left); Add(grid, right, 0, 2);
            return grid;
        }

        static Border Inset(UIElement element, double vertical = 8)
        {
            return new Border { Padding = new Thickness(11,vertical,11,vertical), Child = element };
        }

        FrameworkElement Entry(string title, string detail, string icon, string id, string destination, bool vertical = false)
        {
            var button = Button(title, id, () => Navigate(destination));
            button.Height = double.NaN;
            button.HorizontalAlignment = button.HorizontalContentAlignment = HorizontalAlignment.Stretch;
            button.VerticalAlignment = VerticalAlignment.Stretch;
            button.Padding = vertical ? new Thickness(6,15,6,13) : new Thickness(11,12,10,12);
            button.Tag = "entry";
            button.BorderBrush = Hairline;
            var label = new StackPanel();
            var name = Text(title, 14);
            var sub = Text(detail, 12, Muted);
            var art = Illustration(icon, vertical ? 32 : 28);
            if (vertical)
            {
                label.Children.Add(art);
                label.Children.Add(Gap(8));
                name.TextAlignment = sub.TextAlignment = TextAlignment.Center;
                button.Content = label;
            }
            else
            {
                var layout = Split(35, 0, 10);
                layout.Children.Add(art);
                Add(layout,label,0,2);
                button.Content = layout;
            }
            label.Children.Add(name);
            label.Children.Add(Gap(3));
            label.Children.Add(sub);
            System.Windows.Automation.AutomationProperties.SetHelpText(button, detail);
            return button;
        }

        static Grid Tiles(params FrameworkElement[] items)
        {
            var row = new Grid();
            for(int i=0; i<items.Length; i++)
            {
                if(i>0) row.ColumnDefinitions.Add(new ColumnDefinition { Width=new GridLength(9) });
                row.ColumnDefinitions.Add(new ColumnDefinition());
                Add(row,items[i],0,i*2);
            }
            return row;
        }

        FrameworkElement Home()
        {
            var content = Body();
            var current = Current;
            if (current.Exists)
            {
                var open = Button(T("打开览库", "Open LAN-COVE"), "open-browser", () => Run(async () => {
                    await pipe.Request("open-browser", new { instance_id = current.String("instance_id") });
                }), "blue", glyph:"external");
                content.Children.Add(AddressCard(current,open));
                content.Children.Add(Gap(12));
            }
            var entries = snapshot.List("libraries").OrderByDescending(x => x.Flag("current")).ToList();
            var available = entries.Where(Online).ToList();
            var offline = entries.Count - available.Count;
            var title = new StackPanel();
            title.Children.Add(Text(T("文件目录", "Folders"),15,Black,true));
            title.Children.Add(Text(string.Format(T("{0} 个可用  ·  {1} 个离线", "{0} available  ·  {1} offline"),available.Count,offline),12,Muted));
            var manage = Button(T("管理目录","Manage folders"), "library-list", () => Navigate("libraries"), glyph:"chooser",iconFirst:true);
            content.Children.Add(Pair(title,manage)); content.Children.Add(Gap(7));
            var paths = new StackPanel();
            foreach(var folder in available.Take(3))
            {
                if (paths.Children.Count > 0) paths.Children.Add(Rule());
                var line = Split(18,0,10);
                line.Children.Add(Illustration("folder",18));
                var info = new StackPanel();
                info.Children.Add(Truncated(folder.String("name"),13,true));
                var path = Truncated(folder.String("root"),12); path.Foreground = Muted;
                info.Children.Add(path);
                Add(line,info,0,2);
                var key = folder.String("key");
                var browse = Button(folder.String("name"), "home-browse-" + key, () => Run(async () => {
                    await pipe.Request("browse-directory", new { key });
                }));
                browse.Tag = "entry";
                browse.Background = Brushes.Transparent;
                browse.HorizontalAlignment = browse.HorizontalContentAlignment = HorizontalAlignment.Stretch;
                browse.Height = double.NaN;
                browse.Padding = new Thickness(11,6,12,6);
                browse.BorderThickness = new Thickness(0);
                browse.Content = line;
                browse.ToolTip = T("在览库中浏览  ","Browse in LAN-COVE  ")+folder.String("root");
                paths.Children.Add(browse);
            }
            if(available.Count == 0) paths.Children.Add(Inset(Text(T("暂无可用目录，请打开目录管理。","No folders available. Open Manage folders."),13,Muted)));
            content.Children.Add(Group(paths)); content.Children.Add(Gap(12));

            if (current.Exists)
            {
                var network = Entry(T("网络设置","Network settings"),Permission(current),"globe","go-network","network");
                var write = current.Child("write");
                var detail = !write.Flag("online") ? T("写入位置离线","Upload location offline") :
                    current.String("name") + "  ·  " + (1+current.Integer("additional_locations")) + T(" 个存储位置"," storage locations");
                content.Children.Add(Tiles(network, Entry(T("存储设置","Storage settings"),detail,"disk","go-storage","storage")));
                content.Children.Add(Gap(9));
            }
            content.Children.Add(Tiles(
                Entry(T("三维建模","3D modeling"),T("管理 Blender 组件","Manage Blender"),"cube","model-open","modeling"),
                Entry(T("软件更新","Software updates"),T("检查新版本","Check for updates"),"refresh","update-open","updates")));
            return content;
        }

        static Border Group(UIElement child)
        {
            var box = Box(White,6,0,Hairline); box.Child=child; return box;
        }
        Border WrapCard(UIElement child) { return Group(Inset(child,11)); }

        string Permission(Record current)
        {
            return !current.Flag("shared") ? T("仅本机访问","This computer only") :
                current.Flag("lan_browse") ? T("访客免密只读","Read-only without a key") : T("访客需要访问密钥","Access key required");
        }

        Border AddressCard(Record current, Button open = null)
        {
            var wrap = new Grid();
            var details = new StackPanel {Margin = new Thickness(0,3,8,3)};
            details.Children.Add(Text(current.Flag("shared") ? T("局域网地址","Local network address") : T("本机地址","Local address"),12,Muted));
            var url = MonoText(current.String("address"),14,Black);
            url.TextWrapping = TextWrapping.Wrap;
            details.Children.Add(url);
            var copy = Button(T("复制地址", "Copy address"), "copy-address", () => {
                try { Clipboard.SetText(current.String("address")); Report(T("已复制访问地址。", "Address copied.")); }
                catch (System.Runtime.InteropServices.ExternalException) { Report(T("无法访问剪贴板。请重试。", "Could not access the clipboard."),true); }
            }, glyph:"copy",iconFirst:true);
            var box = Box(Paint("#E5EFFF"),9,12);
            var actions = Row();
            actions.Children.Add(copy);
            if (open != null) { actions.Children.Add(Space(7)); actions.Children.Add(open); }
            actions.HorizontalAlignment=HorizontalAlignment.Right;
            wrap.ColumnDefinitions.Add(new ColumnDefinition());
            var right = new ColumnDefinition { Width = GridLength.Auto };
            wrap.ColumnDefinitions.Add(right);
            wrap.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            wrap.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            wrap.Children.Add(details); Add(wrap,actions,0,1);
            wrap.SizeChanged += delegate {
                bool compact = wrap.ActualWidth < actions.DesiredSize.Width + 255;
                Grid.SetRow(actions,compact ? 1 : 0);
                Grid.SetColumn(actions,compact ? 0 : 1);
                actions.HorizontalAlignment=compact?HorizontalAlignment.Left:HorizontalAlignment.Right;
            };
            box.Child=wrap;
            return box;
        }

        FrameworkElement Libraries()
        {
            var content = Body(T("文件目录", "Folders"));
            var actions = new WrapPanel();
            actions.Children.Add(Button(T("添加已有目录","Add folder"),"library-other",()=>ChooseLibrary(),"blue",glyph:"chooser",iconFirst:true));
            actions.Children.Add(Button(T("新建目录","New library"),"library-create",()=>Navigate("create-library"),glyph:"folder",iconFirst:true));
            actions.Children.Add(Button(T("从备份恢复","Restore backup"),"library-restore",()=>Navigate("restore-library"),glyph:"restore",iconFirst:true));
            foreach(Button b in actions.Children) b.Margin=new Thickness(0,0,6,6);
            content.Children.Add(actions);
            var records = snapshot.List("libraries").OrderByDescending(x=>x.Flag("current")).ToArray();
            if(records.Length==0)content.Children.Add(Text(T("暂无已登记目录","No saved folders"),14,Muted));
            foreach(bool online in new[]{true,false})
            {
                var items = records.Where(x=>Online(x)==online).ToArray();
                if(items.Length==0)continue;
                var section = new StackPanel();
                var heading = Text((online?T("可用","Available"):T("离线或无法访问","Unavailable"))+"  "+items.Length,13,online?Black:Attention,true);
                heading.Margin=new Thickness(0,6,0,6);
                content.Children.Add(heading);
                foreach(var saved in items)
                {
                    if(section.Children.Count>0)section.Children.Add(Rule());
                    var path=saved.String("root");
                    var key=saved.String("key");
                    var info=new StackPanel();
                    var name=Truncated(saved.String("name"),14,true);
                    var count=online && saved.Number("scene_count")>=0 ? string.Format(T("{0} 项资产 · {1} 个场景","Assets {0} · Scenes {1}"),saved.Number("asset_count"),saved.Number("scene_count")) : "";
                    var countLabel = Text(count,12,Muted);
                    var caption = Pair(name,countLabel);
                    caption.SizeChanged += delegate {
                        countLabel.Visibility = caption.ActualWidth < (english ? 245 : 185) ? Visibility.Collapsed : Visibility.Visible;
                        if(countLabel.Visibility==Visibility.Collapsed && count.Length>0) System.Windows.Automation.AutomationProperties.SetHelpText(name,count);
                    };
                    info.Children.Add(caption);
                    var location=Truncated(path.Length>0?path:T("待定位","Locate folder"),12);location.Foreground=Muted;
                    info.Children.Add(location);
                    var buttons=Row();
                    buttons.Children.Add(!online || path.Length==0 ?
                        Button(T("重新定位","Locate"),"locate-"+saved.String("instance_id"),()=>ChooseLibrary(saved)) :
                        Button(T("浏览","Browse"),"browse-"+key,()=>Run(async()=>{await pipe.Request("browse-directory",new { key });})));
                    if(!saved.Flag("current") && path.Length>0){
                        buttons.Children.Add(Space(6));
                        var remove=Button(T("移除登记","Unregister"),"forget-"+key,()=>Run(async()=>{
                            await pipe.Request("forget-directory",new { key });
                            await Refresh();Report(T("已移除登记，磁盘文件保留。","Unregistered. Files kept on disk."));
                        }));
                        remove.ToolTip=T("仅从列表移除，保留磁盘文件。","Remove from the list only. Files stay on disk.");
                        buttons.Children.Add(remove);
                    }
                    section.Children.Add(Inset(Pair(info,buttons),7));
                }
                content.Children.Add(Group(section));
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
