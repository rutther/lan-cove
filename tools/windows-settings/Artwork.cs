using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace LanCoveSettings
{
    sealed partial class SettingsWindow
    {
        // WPF drawings stay sharp at every display scale. Coordinates are in a 64-unit artboard.
        sealed class Artwork
        {
            readonly DrawingGroup drawing = new DrawingGroup();
            public Artwork()
            {
                drawing.Children.Add(new GeometryDrawing(Brushes.Transparent, null,
                    new RectangleGeometry(new Rect(0, 0, 64, 64))));
            }

            public void Layer(string outline, string light, string shade = null)
            {
                Brush fill = Paint(light);
                if (shade != null)
                    fill = new LinearGradientBrush(((SolidColorBrush)fill).Color,
                        ((SolidColorBrush)Paint(shade)).Color, 70);
                drawing.Children.Add(new GeometryDrawing(fill, null, Geometry.Parse(outline)));
            }

            public void Line(string outline, string tint, double weight)
            {
                var pen = new Pen(Paint(tint), weight) {
                    StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round
                };
                drawing.Children.Add(new GeometryDrawing(null,pen,Geometry.Parse(outline)));
            }

            public Image Finish(double size)
            {
                drawing.Freeze();
                return new Image { Source = new DrawingImage(drawing), Width = size, Height = size,
                    VerticalAlignment = VerticalAlignment.Center, IsHitTestVisible = false };
            }
        }

        static Image Illustration(string kind, double size)
        {
            var a = new Artwork();
            const string snow = "#FFFFFF";
            switch (kind)
            {
                case "folder":
                case "backup":
                case "restore":
                    a.Layer("M4 15 Q4 10 10 10 H24 L30 16 H53 Q59 16 59 22 V48 Q59 53 54 53 H9 Q4 53 4 48Z","#FFCC54","#DC7400");
                    a.Layer("M10 26 L11 19 H53 V35 H10Z","#FFF9F0","#FFF2D3");
                    a.Layer("M4 26 Q4 22 9 22 H56 Q61 22 60 27 L57 49 Q56 54 51 54 H11 Q6 54 6 49Z","#FFE67D","#FFAF24");
                    a.Line("M9 23 H56","#FFF1A4",1.4);
                    if (kind == "backup") {
                        a.Layer("M30 34 H62 V52 Q62 57 57 57 H35 Q30 57 30 52Z","#458DFD","#1143CA");
                        a.Layer("M28 32 Q28 29 31 29 H61 Q64 29 64 32 V36 H28Z","#96DEFF","#579CFF");
                        a.Line("M42 43 H50",snow,3);
                    }
                    if (kind == "restore") {
                        a.Layer("M46 27 A16 16 0 1 1 45.99 27Z","#40C9FF","#075BDE");
                        a.Line("M38 42 A8 8 0 1 1 42 50 M38 36 V42 H44",snow,2.9);
                    }
                    break;
                case "disk":
                case "migrate":
                    a.Layer("M4 41 L11 16 Q12 12 18 12 H46 Q52 12 53 16 L60 41Z","#B2E6FF","#529CFF");
                    a.Layer("M4 39 Q4 35 9 35 H55 Q60 35 60 40 V49 Q60 54 55 54 H9 Q4 54 4 49Z","#3474E8","#173DB1");
                    a.Line("M12 44 H25","#D0F4FF",3);
                    a.Line("M51 44 H52","#62F7FF",3);
                    if (kind == "migrate") {
                        a.Layer("M38 4 A17 17 0 1 1 37.99 4Z","#658BFF","#1942DC");
                        a.Line("M29 17 H46 L42 13 M47 25 H30 L34 29",snow,2.7);
                    }
                    break;
                case "verify":
                    a.Layer("M32 3 Q43 10 57 12 V29 Q56 49 32 61 Q8 49 7 29 V12 Q21 10 32 3Z","#55D5FF","#1253D4");
                    a.Layer("M32 3 Q43 10 57 12 V29 Q56 49 32 61Z","#154EF2","#112DAD");
                    a.Line("M19 31 L28 40 L45 22",snow,5);
                    break;
                case "cleanup":
                    a.Layer("M24 20 Q29 14 35 19 L56 35 Q61 39 56 45 L45 58 H20 L6 47 Q3 44 6 40Z","#FFAD85","#F45244");
                    a.Layer("M6 40 L15 30 L41 51 L35 58 H20 L6 47 Q3 44 6 40Z","#8CDFFF","#327AF6");
                    a.Layer("M46 2 Q47 12 56 13 Q47 14 46 24 Q45 14 36 13 Q45 12 46 2 M58 16 Q59 21 64 22 Q59 23 58 28 Q57 23 52 22 Q57 21 58 16","#FFCF49","#FF8D17");
                    break;
                case "cube":
                    a.Layer("M32 3 L59 18 L32 34 L5 18Z","#FFC45C","#FF8A32");
                    a.Layer("M5 18 L32 34 V62 L5 46Z","#FFAA42","#FA6427");
                    a.Layer("M59 18 L32 34 V62 L59 46Z","#FF7323","#D83911");
                    a.Line("M19 11 L45 26 V40","#FFF0B3",3);
                    break;
                case "globe":
                    a.Layer("M32 4 A28 28 0 1 1 31.99 4Z","#56DCFF","#0041D8");
                    a.Line("M5 32 H59 M32 5 C15 16 15 48 32 59 C49 48 49 16 32 5 M11 15 Q32 27 53 15 M11 49 Q32 37 53 49","#D6FAFF",2.5);
                    break;
                default:
                    a.Layer("M32 4 A28 28 0 1 1 31.99 4Z","#43CFFF","#163EF2");
                    a.Line("M32 47 V17 L19 30 M32 17 L45 30",snow,5);
                    break;
            }
            return a.Finish(size);
        }

        static Image ReleaseArt(string state)
        {
            var a = new Artwork();
            a.Layer("M32 6 A26 26 0 1 1 31.99 6Z","#E2F3FF","#FBFDFF");
            a.Layer("M7 42 Q6 40 9 39 L30 30 Q32 29 34 30 L55 39 Q58 40 57 42 V44 Q57 45 55 46 L34 55 Q32 56 30 55 L9 46 Q7 45 7 44Z","#448FFF","#1338CD");
            a.Layer("M8 40 L32 30 L56 40 L32 51Z","#72E5FF","#2877FF");
            a.Layer("M7 34 Q6 32 9 31 L30 22 Q32 21 34 22 L55 31 Q58 32 57 34 V36 Q57 37 55 38 L34 47 Q32 48 30 47 L9 38 Q7 37 7 36Z","#A9ECFFFF","#982F80FF");
            a.Line("M8 34 L32 44 L56 34","#D2FFFFFF",0.6);
            a.Layer("M32 7 A16 16 0 1 1 31.99 7Z","#87DDFF","#0A46CE");
            a.Layer("M32 8 A15 15 0 1 1 31.99 8Z",state=="error" ? "#FFB94B" : "#45B9FF",
                state=="error" ? "#DF5019" : "#1436E8");
            if(state=="current" || state=="verified")
                a.Line("M24.8 23 L30 28.2 L39.8 17.8","#FFFFFF",3);
            else if(state=="error")
                a.Line("M32 15 V25 M32 30 V30.2","#FFFFFF",3);
            else if(state=="downloading")
                a.Line("M32 16 V30 L25.5 23.5 M32 30 L38.5 23.5","#FFFFFF",3);
            else if(state=="checking")
                a.Line("M30 15 A6 6 0 1 1 29.99 15 M34.5 25.5 L40 31","#FFFFFF",2.6);
            else a.Line("M32 30 V16 L25.5 22.5 M32 16 L38.5 22.5","#FFFFFF",3);
            a.Layer("M11 13 Q11 17 15 17 Q11 17 11 21 Q11 17 7 17 Q11 17 11 13 M53 6 Q53 12 59 12 Q53 12 53 18 Q53 12 47 12 Q53 12 53 6","#FFBC2F","#FF8F00");
            a.Layer("M60 23 A1.4 1.4 0 1 1 59.99 23Z M5 26 A1 1 0 1 1 4.99 26Z","#54BAFF");
            return a.Finish(130);
        }
    }
}
