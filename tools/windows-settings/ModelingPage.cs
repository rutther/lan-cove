using System;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        async Task<FrameworkElement> ModelingPage()
        {
            var body = Body(T("三维建模", "3D modeling"));
            var box = Box(White, 7, 12, Hairline);
            var panel = new StackPanel();
            box.Child = panel;
            body.Children.Add(box);

            Action<Record> render = null;
            Action<string, string> change = (action, path) => Run(async () => {
                var next = await pipe.Request("model-change", new {action = action, package = path});
                if (!closed && screen == "modeling") render(next);
            });
            render = state => {
                panel.Children.Clear();
                bool busy = state.Flag("busy"), installed = state.Flag("installed");
                string error = state.String("error"), done = state.String("done");
                var head = new WrapPanel();
                head.Children.Add(Tile("cube", Blue));
                head.Children.Add(Space(12));
                head.Children.Add(Text("Blender " + state.String("version"), 20, Black, true));
                head.Children.Add(Space(12));
                string label = busy ? T("处理中", "Working") :
                    error.Length > 0 ? T("请检查", "Check required") :
                    installed ? T("已安装", "Installed") : T("未安装", "Not installed");
                head.Children.Add(Pill(label, Soft, error.Length > 0 ? Attention : Black, false));
                panel.Children.Add(head);
                panel.Children.Add(Gap(14));
                var intro = Text(T("从本机生成可编辑工程和三维场景包。仅浏览、摆放或分享模型时无需安装。",
                    "Build editable projects and scene packages locally. Viewing, arranging and sharing models work without this component."), 14, Muted);
                intro.TextWrapping = TextWrapping.Wrap;
                panel.Children.Add(intro);
                panel.Children.Add(Gap(12));
                if (state.String("path").Length > 0) {
                    panel.Children.Add(Rule());
                    panel.Children.Add(Gap(10));
                    panel.Children.Add(Text(T("安装位置", "Install location"), 13, Muted));
                    panel.Children.Add(Gap(4));
                    var location = Text(state.String("path"), 14);
                    location.TextWrapping = TextWrapping.Wrap;
                    panel.Children.Add(location);
                    panel.Children.Add(Gap(12));
                }
                if (busy) {
                    var pending = state.String("pending");
                    panel.Children.Add(Text(pending == "check" ? T("正在校验文件并试运行…", "Verifying files and launch…") :
                        pending == "remove" ? T("正在核对并移除组件…", "Checking and removing the component…") :
                        T("正在校验组件包、解压并试运行…", "Checking package, extracting and testing…"), 14, Blue));
                    panel.Children.Add(Gap(10));
                    panel.Children.Add(new ProgressBar { IsIndeterminate = true, Height = 4 });
                    PollPage(() => pipe.Request("model-status", null), current => {
                        if (!current.Flag("busy")) { StopPagePolling(); render(current); }
                    });
                    return;
                }
                var actions = new WrapPanel();
                var choose = Button(installed ? T("重新安装", "Reinstall") : T("选择组件包", "Choose package"),
                    "model-install", () => {
                        var picker = new OpenFileDialog { Filter = "LAN-COVE Blender (*.zip)|*.zip", CheckFileExists = true };
                        if (picker.ShowDialog(this) == true) change("install", picker.FileName);
                    }, installed ? "outline" : "blue", glyph: "folder", iconFirst: true);
                if (installed) {
                    var test = Button(T("检查组件", "Verify"), "model-check", () => change("check", null), "blue");
                    test.Margin = new Thickness(0, 0, 10, 0);
                    actions.Children.Add(test);
                }
                actions.Children.Add(choose);
                if (state.Flag("present")) {
                    var remove = Button(T("移除组件", "Remove"), "model-remove", () => {
                        if (MessageBox.Show(this, T("移除览库的独立建模组件？已生成的工程和存储库将保留。",
                            "Remove the private modeling component? Your projects and libraries will be kept."),
                            T("移除组件", "Remove component"), MessageBoxButton.YesNo, MessageBoxImage.Question,
                            MessageBoxResult.No) == MessageBoxResult.Yes) change("remove", null);
                    });
                    remove.Margin = new Thickness(10, 0, 0, 0);
                    actions.Children.Add(remove);
                }
                panel.Children.Add(actions);
                if (done.Length > 0 || error.Length > 0) {
                    panel.Children.Add(Gap(15));
                    string msg = error.Length > 0 ? error : done == "remove" ? T("已移除建模组件。", "Component removed.") :
                        T("文件校验和独立启动测试已通过。", "File verification and launch test passed.");
                    if (state.String("recovery").Length > 0)
                        msg += T("  原目录已保留在 ", "  Previous files kept at ") + state.String("recovery");
                    var result = Text(msg, 14, error.Length > 0 ? Attention : Paint("#146647"));
                    result.TextWrapping = TextWrapping.Wrap;
                    panel.Children.Add(result);
                }
            };
            var stateNow = await pipe.Request("model-status", null);
            render(stateNow);
            body.Children.Add(Gap(12));
            body.Children.Add(Text(T("使用说明", "Using this component"), 16, Black, true));
            body.Children.Add(Gap(8));
            foreach (var line in new [] {
                T("可重新运行完整安装包，勾选独立建模组件，或在这里导入览库专用 ZIP。", "Run the full installer again and select the modeling component, or import a LAN-COVE ZIP here."),
                T("建模按需启动，使用独立配置和临时目录。个人 Blender 及其设置保持原样。", "Modeling runs on demand with a private profile. Your own Blender installation and preferences stay separate."),
                T("将本机览库网址和素材目录交给有本机文件权限的 AI 助手。只运行可信的建模脚本。", "Give a local AI assistant the library URL and source folders. Run only trusted local scripts.")
            }) {
                var text = Text(line, 14, Muted);
                text.TextWrapping = TextWrapping.Wrap;
                body.Children.Add(text);
                body.Children.Add(Gap(5));
            }
            return body;
        }
    }
}
