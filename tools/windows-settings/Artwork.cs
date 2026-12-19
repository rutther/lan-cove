using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        // Keep strokes and optical margins proportional on a common 24-unit grid.
        sealed class Artwork
        {
            readonly DrawingGroup drawing = new DrawingGroup();
            public Artwork()
            {
                drawing.Children.Add(new GeometryDrawing(Brushes.Transparent, null,
                    new RectangleGeometry(new Rect(0, 0, 24, 24))));
            }

            public void Path(string data, Brush stroke, Brush fill = null, double width = 1.4)
            {
                Pen pen = stroke == null ? null : new Pen(stroke, width) {
                    StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round
                };
                drawing.Children.Add(new GeometryDrawing(fill, pen, Geometry.Parse(data)));
            }

            public Image Finish(double size)
            {
                drawing.Freeze();
                return new Image { Source = new DrawingImage(drawing), Width = size, Height = size,
                    VerticalAlignment = VerticalAlignment.Center, IsHitTestVisible = false };
            }
        }

        static readonly Brush Ink = Paint("#234368"), Tint = Paint("#DBEAFF");

        static Image Illustration(string kind, double size)
        {
            var a = new Artwork();
            switch (kind)
            {
                case "folder":
                    a.Path("M2 7 Q2 4 4.5 4 H9 L11.5 6.5 H19.5 Q22 6.5 22 9 V17 Q22 20 19 20 H5 Q2 20 2 17Z",Blue,Tint);
                    a.Path("M2 9 H22",Blue);
                    break;
                case "backup":
                    a.Path("M3 9 H21 V18 Q21 20.5 18.5 20.5 H5.5 Q3 20.5 3 18Z",Ink);
                    a.Path("M2 5 Q2 3.5 3.5 3.5 H20.5 Q22 3.5 22 5 V8 Q22 9 21 9 H3 Q2 9 2 8Z",Blue,Tint);
                    a.Path("M9 13 H15",Blue,null,1.7);
                    break;
                case "restore":
                    a.Path("M3 11 A9 9 0 1 1 5 17",Ink);
                    a.Path("M3 6 V11 H8",Blue,null,1.7);
                    a.Path("M12 7.5 V12.5 L15.5 14.5",Blue,null,1.7);
                    break;
                case "migrate":
                    a.Path("M2 7 H20 M15.5 2.5 L20 7 L15.5 11.5",Blue,null,1.7);
                    a.Path("M22 17 H4 M8.5 12.5 L4 17 L8.5 21.5",Ink,null,1.7);
                    break;
                case "verify":
                    a.Path("M12 2 Q16 4.4 20 5 V11 Q20 18.5 12 22 Q4 18.5 4 11 V5 Q8 4.4 12 2 Z",Ink,Tint);
                    a.Path("M8.2 11.7 L11 14.5 L16 9.5",Blue,null,1.8);
                    break;
                case "cleanup":
                    a.Path("M4 17 Q2.5 15.5 4 14 L13 4 Q14.5 2.5 16 4 L21 8.5 Q22.5 10 21 11.5 L12.7 20.5 H8Z",Ink);
                    a.Path("M4 17 Q2.5 15.5 4 14 L7 10.7 L15.5 18 L13 20.5 H8Z",Blue,Tint);
                    a.Path("M12 20.5 H22",Blue);
                    break;
                case "disk":
                    a.Path("M2.4 14 L5 5.5 Q5.4 4 7 4 H17 Q18.6 4 19 5.5 L21.6 14",Ink);
                    a.Path("M5 12.5 H19 Q22 12.5 22 15.5 V17 Q22 20 19 20 H5 Q2 20 2 17 V15.5 Q2 12.5 5 12.5Z",Ink,Tint);
                    a.Path("M6 16.2 H10 M18 16.2 H18.1",Blue,null,1.8);
                    break;
                case "cube":
                    a.Path("M12 2 L21 7 L12 12 L3 7Z",null,Tint);
                    a.Path("M12 2 L21 7 V17 L12 22 L3 17 V7Z",Ink);
                    a.Path("M3 7 L12 12 L21 7 M12 12 V22",Blue);
                    break;
                case "globe":
                    a.Path("M12 2 C5.8 6 5.8 18 12 22 C18.2 18 18.2 6 12 2Z",Blue,Tint);
                    a.Path("M2 12 H22",Blue);
                    a.Path("M12 2 A10 10 0 1 1 11.99 2Z",Ink);
                    break;
                case "refresh":
                    a.Path("M3 10 A9.2 9.2 0 0 1 20 7 L20.8 9 M20.8 4 V9 H15.8",Blue,null,1.65);
                    a.Path("M21 14 A9.2 9.2 0 0 1 4 17 L3.2 15 M3.2 20 V15 H8.2",Ink,null,1.65);
                    break;
                default: throw new ArgumentOutOfRangeException("kind");
            }
            return a.Finish(size);
        }

        static Image ReleaseArt(string state)
        {
            var a = new Artwork();
            var accent = state == "error" ? Attention : Blue;
            a.Path("M20.7 9 A9.2 9.2 0 1 0 20.7 15",accent,null,1.05);
            a.Path("M17.2 8.1 L20.7 9 L21.6 5.5",accent,null,1.05);
            string mark;
            switch (state)
            {
                case "current":
                case "verified": mark = "M8.3 12.1 L10.9 14.7 L15.8 9.8"; break;
                case "error": mark = "M12 7.8 V12.4 M12 15.8 V15.86"; break;
                case "downloading": mark = "M12 8 V16 M8.6 12.6 L12 16 L15.4 12.6"; break;
                case "checking": mark = "M11 7.6 A3.4 3.4 0 1 1 10.99 7.6 M13.5 13.5 L16.1 16.1"; break;
                default: mark = "M12 16 V8 M8.6 11.4 L12 8 L15.4 11.4"; break;
            }
            a.Path(mark,accent,null,1.25);
            return a.Finish(82);
        }
    }
}
