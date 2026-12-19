using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using ShapePath = System.Windows.Shapes.Path;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        static readonly Brush Black = Brushes.Black, White = Brushes.White;
        static readonly Brush Blue = Paint("#0032FF"), Hairline = Paint("#D9D9D9"), Line = Paint("#BFBFBF");
        static readonly Dictionary<string, Geometry> Glyphs = new Dictionary<string, Geometry> {
            {"backup",Geometry.Parse("M4 15V20H20V15 M12 3V15 M7 10L12 15L17 10")},
            {"verify",Geometry.Parse("M12 2L20 5V12Q20 18 12 22Q4 18 4 12V5Z M8 11L11 14L16 9")},
            {"cleanup",Geometry.Parse("M4 18L14 4L21 10L12 21H7Z M9 11L16 17 M12 21H21")},
            {"migrate",Geometry.Parse("M3 6H21 M16 2L21 6L16 10 M21 18H3 M8 14L3 18L8 22")},
            {"folder", Geometry.Parse("M3,7.5 H10 L12,9.5 H21 V20 H3 Z M3,7.5 V5 H10 L11.5,6.5 H21 V9.5")},
            {"cube", Geometry.Parse("M12 2L21 7V17L12 22L3 17V7Z M3 7L12 12L21 7 M12 12V22")},
            {"chooser", Geometry.Parse("M3,7.5 H10 L12,9.5 H21 V20 H3 Z M10,14.5 H16 M13.8,12.2 L16,14.5 13.8,16.8")},
            {"globe", Geometry.Parse("M20.5,12 A8.5,8.5 0 1 1 3.5,12 A8.5,8.5 0 1 1 20.5,12 M15.5,12 A3.5,8.5 0 1 1 8.5,12 A3.5,8.5 0 1 1 15.5,12 M4,12 H20")},
            {"disk", Geometry.Parse("M3.5,13.5 L6.2,6.5 H17.8 L20.5,13.5 V18.5 H3.5 Z M3.5,13.5 H20.5 M15,16 H18")},
            {"external", Geometry.Parse("M13,4 H20 V11 M20,4 L11,13 M18,14 V19 H5 V6 H10")},
            {"arrow", Geometry.Parse("M4.5,12 H18.5 M13.5,7 L18.5,12 13.5,17")},
            {"back", Geometry.Parse("M19,12 H5 M10,7 L5,12 10,17")},
            {"refresh", Geometry.Parse("M20,10 A8.3,8.3 0 1 0 19.3,16 M20,10 V4.4 M20,10 H14.4")},
            {"copy", Geometry.Parse("M8,8 H19 V20 H8 Z M15,8 V6 H5 V16 H8")},
            {"chevron", Geometry.Parse("M6.5,9 L12,14.5 17.5,9")},
            {"min", Geometry.Parse("M3,12 H21")},
            {"max", Geometry.Parse("M3,3 H21 V21 H3 Z")},
            {"restore", Geometry.Parse("M3,7 H17 V21 H3 Z M7,7 V3 H21 V17 H17")},
            {"close", Geometry.Parse("M4,4 L20,20 M4,20 L20,4")}
        };

        static FrameworkElement WithIcon(string title, string glyph, Brush color)
        {
            var row = Row(); row.Children.Add(Tile(glyph, color)); row.Children.Add(Space(11));
            row.Children.Add(Text(title, 16, null, true));
            return row;
        }

        static Border Tile(string icon, Brush background, double size = 28)
        {
            var tile = Box(background, size == 38 ? 11 : 8, 0);
            tile.Width = size; tile.Height = size; tile.Child = Symbol(icon, size == 38 ? 20 : 17, White);
            return tile;
        }

        Button Button(string title, string id, Action action, string kind = "outline", double width = 0,
            string glyph = null, bool iconFirst = false, double height = 32)
        {
            var button = new Button { Style = (Style) FindResource("Action"), Height = height,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Center };
            if (width > 0) button.Width = width;
            var inverse = kind == "inverse";
            if (kind == "blue" || kind == "black" || inverse) {
                button.Background = Blue;
                button.Foreground = White;
                button.BorderBrush = inverse ? White : button.Background;
            } else if (kind == "white") button.BorderThickness = new Thickness(0);
            var row = Row();
            var text = Text(title, 13, null, kind == "blue");
            var color = new System.Windows.Data.Binding("Foreground") { Source = button };
            text.SetBinding(TextBlock.ForegroundProperty, color);
            var sign = glyph == null ? null : Symbol(glyph, id.StartsWith("copy") ? 15 : 17, Black);
            if (sign != null) sign.SetBinding(ShapePath.StrokeProperty, color);
            if (iconFirst && sign != null) { row.Children.Add(sign); row.Children.Add(Space(6)); }
            row.Children.Add(text);
            if (!iconFirst && sign != null) { row.Children.Add(Space(8)); row.Children.Add(sign); }
            button.Content = row;
            var enabledInk = button.Foreground;
            button.IsEnabledChanged += delegate { button.Foreground = button.IsEnabled ? enabledInk : Paint("#696969"); };
            if (id == "copy-home") button.Padding = new Thickness(8, 0, 8, 0);
            Identify(button, id, title);
            button.Click += delegate { action(); };
            return button;
        }

        static TextBlock Text(string value, double size, Brush color = null, bool strong = false)
        {
            return new TextBlock { Text = value, TextWrapping = TextWrapping.Wrap, FontSize = size, Foreground = color ?? Black,
                FontWeight = strong ? FontWeights.SemiBold : FontWeights.Normal, VerticalAlignment = VerticalAlignment.Center };
        }
        static TextBlock Truncated(string value, double size, bool strong = false)
        {
            var text = Text(value, size, Black, strong); text.TextWrapping = TextWrapping.NoWrap; text.TextTrimming = TextTrimming.CharacterEllipsis;
            text.ToolTip = value;
            ToolTipService.SetInitialShowDelay(text, 650);
            text.ToolTipOpening += delegate(object sender, ToolTipEventArgs args) {
                var formatted = new FormattedText(text.Text, CultureInfo.CurrentUICulture, text.FlowDirection,
                    new Typeface(text.FontFamily, text.FontStyle, text.FontWeight, text.FontStretch), text.FontSize,
                    text.Foreground, VisualTreeHelper.GetDpi(text).PixelsPerDip);
                if (text.TextWrapping == TextWrapping.NoWrap)
                    args.Handled = formatted.WidthIncludingTrailingWhitespace <= text.ActualWidth;
                else if (text.ActualWidth > 0)
                {
                    formatted.MaxTextWidth = text.ActualWidth;
                    if (!double.IsNaN(text.LineHeight)) formatted.LineHeight = text.LineHeight;
                    args.Handled = formatted.Height <= text.ActualHeight + .5;
                }
            };
            return text;
        }
        static TextBlock MonoText(string value, double size, Brush color)
        {
            var text = Text(value, size, color, true); text.FontFamily = Mono; return text;
        }
        static Border Fact(string label, string value)
        {
            var text = new StackPanel(); text.Children.Add(Text(label, 13)); text.Children.Add(Gap(6)); text.Children.Add(Text(value, 15, null, true));
            return new Border { Child = text };
        }
        static Border Pill(string value, Brush background, Brush ink, bool dotted, double height = 25, Brush edge = null)
        {
            var pill = Box(background, height / 2, 0, edge); pill.Padding = new Thickness(9, 0, 9, 0); pill.Height = height; pill.HorizontalAlignment = HorizontalAlignment.Left;
            var row = Row();
            if (dotted) {
                row.Children.Add(new System.Windows.Shapes.Ellipse { Width = 7, Height = 7, Fill = Blue }); row.Children.Add(Space(6));
            }
            row.Children.Add(Text(value, 12, ink, true)); pill.Child = row; return pill;
        }
        static ShapePath Symbol(string key, double size, Brush stroke)
        {
            return new ShapePath { Data = Glyphs[key], Width = size, Height = size, Stretch = Stretch.Uniform, Margin = new Thickness(0),
                VerticalAlignment = VerticalAlignment.Center, HorizontalAlignment = HorizontalAlignment.Center, Stroke = stroke,
                StrokeThickness = key == "min" || key == "max" || key == "close" || key == "restore" ? 1 : 1.2,
                StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round, IsHitTestVisible = false };
        }
        static Grid Split(double left, double right, double gap)
        {
            var grid = new Grid();
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = left > 0 ? new GridLength(left) : new GridLength(1, GridUnitType.Star) });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(gap) });
            grid.ColumnDefinitions.Add(new ColumnDefinition { Width = right > 0 ? new GridLength(right) : new GridLength(1, GridUnitType.Star) });
            return grid;
        }
        static Border Box(Brush color, double radius, double padding, Brush edge = null) { return Box(color, new CornerRadius(radius), padding, edge); }
        static Border Box(Brush color, CornerRadius radius, double padding, Brush edge = null)
        {
            return new Border { Background = color, CornerRadius = radius, Padding = new Thickness(padding),
                BorderBrush = edge, BorderThickness = new Thickness(edge == null ? 0 : 1) };
        }
        static Border Rule() { return new Border { Height = 1, Background = Hairline }; }
        static Border Gap(double height) { return new Border { Height = height }; }
        static Border Space(double width) { return new Border { Width = width }; }
        static StackPanel Row() { return new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center }; }
        static Brush Paint(string color) { var brush = (Brush) new BrushConverter().ConvertFromString(color); brush.Freeze(); return brush; }
        static void Add(Grid parent, UIElement item, int row, int column) { Grid.SetRow(item, row); Grid.SetColumn(item, column); parent.Children.Add(item); }
        static void Identify(DependencyObject thing, string id, string name) { AutomationProperties.SetAutomationId(thing, id); AutomationProperties.SetName(thing, name); }
        static Stream Resource(string name) { return ResourcesAssembly.GetManifestResourceStream(name); }

        static ImageSource ImageResource(string name)
        {
            var bitmap = new BitmapImage();
            using (var stream = Resource(name)) {
                bitmap.BeginInit(); bitmap.CacheOption = BitmapCacheOption.OnLoad; bitmap.StreamSource = stream; bitmap.EndInit();
            }
            bitmap.Freeze(); return bitmap;
        }
    }
}
