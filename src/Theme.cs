using System;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

namespace NEKOJOMHUB
{
    public static class Theme
    {
        public static bool Dark = true;
        public static Color Bg, Panel, Panel2, Border, Text, Muted, Sel;
        public static Color Accent = Color.FromArgb(225, 29, 46);      // NEKOJOMHUB red #E11D2E
        public static Color Good = Color.FromArgb(46, 170, 80);
        public static Color Bad = Color.FromArgb(240, 60, 60);
        public static Color Warn = Color.FromArgb(235, 160, 30);
        public static Color Info = Color.FromArgb(96, 150, 205);
        public static Color Purple = Color.FromArgb(255, 90, 60);      // kept name for compat - now the red-orange accent #FF5A3C

        public static readonly Font Base = new Font("Segoe UI", 9F);
        public static readonly Font Bold = new Font("Segoe UI", 9F, FontStyle.Bold);
        public static readonly Font Small = new Font("Segoe UI", 8.25F);
        public static readonly Font Big = new Font("Segoe UI Semibold", 15F);
        public static readonly Font Mono = new Font("Consolas", 8.5F);
        public static readonly Font Stat = new Font("Segoe UI Semibold", 13F);
        public static readonly Font CardName = new Font("Segoe UI Semibold", 10.5F);

        static Theme() { Set(true); }

        static Image logoImg;

        // The NEKOJOMHUB logo: embedded in the exe (/resource:logo.png), with a plain
        // logo.png file next to the exe as fallback. Null when neither exists.
        public static Image GetLogo()
        {
            if (logoImg != null) return logoImg;
            try
            {
                using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("NEKOJOMHUB.logo.png"))
                {
                    if (s != null)
                    {
                        byte[] bytes = new byte[s.Length];
                        int off = 0;
                        while (off < bytes.Length)
                        {
                            int nRead = s.Read(bytes, off, bytes.Length - off);
                            if (nRead <= 0) break;
                            off += nRead;
                        }
                        logoImg = Image.FromStream(new MemoryStream(bytes));
                        return logoImg;
                    }
                }
            }
            catch (Exception) { }
            try
            {
                string dir = Path.GetDirectoryName(Application.ExecutablePath) ?? "";
                string f = Path.Combine(dir, "logo.png");
                if (File.Exists(f)) { logoImg = Image.FromFile(f); return logoImg; }
            }
            catch (Exception) { }
            return null;
        }

        public static void Set(bool dark)
        {
            Dark = dark;
            if (dark)
            {
                // red & black
                Bg = Color.FromArgb(10, 10, 12);
                Panel = Color.FromArgb(19, 19, 22);
                Panel2 = Color.FromArgb(26, 26, 31);
                Border = Color.FromArgb(42, 42, 51);
                Text = Color.FromArgb(245, 245, 247);
                Muted = Color.FromArgb(156, 156, 166);
                Sel = Color.FromArgb(74, 18, 24);
            }
            else
            {
                // red & white
                Bg = Color.FromArgb(245, 241, 241);
                Panel = Color.White;
                Panel2 = Color.FromArgb(242, 236, 236);
                Border = Color.FromArgb(228, 215, 215);
                Text = Color.FromArgb(26, 26, 31);
                Muted = Color.FromArgb(110, 106, 112);
                Sel = Color.FromArgb(250, 219, 217);
            }
        }

        // Recursively paints a control tree. Controls carry a role in Tag: "card", "muted", "section", "inset", "rows" ...
        public static void Apply(Control c)
        {
            string tag = c.Tag as string;
            if (tag == null) tag = "";
            NativeTheme.Apply(c);

            if (c is Form)
            {
                c.BackColor = Bg;
                c.ForeColor = Text;
            }
            else if (c is RoundButton || c is GradientButton || c is InfoIcon || c is DarkCombo)
            {
                if (c is DarkCombo)
                {
                    // the typing area of an editable combo (Group, Place ID) is drawn by Windows from these colours
                    c.BackColor = Panel2;
                    c.ForeColor = Text;
                }
                c.Invalidate();                       // these paint themselves from the theme colours
            }
            else if (c is RoundTextBox)
            {
                ((RoundTextBox)c).ApplyColors();
                return;                               // do not restyle the inner text box
            }
            else if (c is ListView)
            {
                c.BackColor = tag == "rows" ? Panel : Panel2;
                c.ForeColor = Text;
                ((ListView)c).BorderStyle = BorderStyle.None;
                c.Invalidate();
            }
            else if (c is TextBox)
            {
                c.BackColor = tag == "log" ? Panel : Panel2;
                c.ForeColor = Text;
                if (!(c.Parent is NumericUpDown)) ((TextBox)c).BorderStyle = BorderStyle.FixedSingle;
            }
            else if (c is ComboBox)
            {
                c.BackColor = Panel2;
                c.ForeColor = Text;
                ((ComboBox)c).FlatStyle = FlatStyle.Flat;
            }
            else if (c is NumericUpDown)
            {
                c.BackColor = Panel2;
                c.ForeColor = Text;
            }
            else if (c is Button)
            {
                Button b = (Button)c;
                b.FlatStyle = FlatStyle.Flat;
                b.FlatAppearance.BorderSize = 1;
                b.BackColor = Panel2;
                b.ForeColor = Text;
                b.FlatAppearance.BorderColor = Border;
            }
            else if (c is CheckBox || c is RadioButton)
            {
                c.ForeColor = tag == "muted" ? Muted : Text;
                c.BackColor = Color.Transparent;
            }
            else if (c is Label)
            {
                Color fc = Text;
                if (tag == "muted") fc = Muted;
                else if (tag == "section") fc = Accent;
                else if (tag == "good") fc = Good;
                else if (tag == "bad") fc = Bad;
                else if (tag == "warn") fc = Warn;
                c.ForeColor = fc;
                c.BackColor = Color.Transparent;
            }
            else if (c is SplitContainer)
            {
                c.BackColor = Bg;
            }
            else if (c is Panel || c is TableLayoutPanel || c is FlowLayoutPanel)
            {
                if (tag == "card") c.BackColor = Panel;
                else if (tag == "card2") c.BackColor = Panel2;
                else if (tag == "panel2") c.BackColor = Panel2;
                else if (tag == "line") c.BackColor = Border;
                else if (tag == "accent") c.BackColor = Accent;
                else if (tag == "preview") c.BackColor = Bg;
                else c.BackColor = Bg;
                c.ForeColor = Text;
            }

            foreach (Control child in c.Controls) Apply(child);
        }
    }

    public class BufferedListView : ListView
    {
        public BufferedListView()
        {
            DoubleBuffered = true;
        }
    }

    public class BufferedPanel : Panel
    {
        public BufferedPanel()
        {
            DoubleBuffered = true;
            ResizeRedraw = true;
        }
    }

    public class DarkColors : ProfessionalColorTable
    {
        public override Color ToolStripDropDownBackground { get { return Theme.Panel; } }
        public override Color MenuBorder { get { return Theme.Border; } }
        public override Color MenuItemBorder { get { return Theme.Accent; } }
        public override Color MenuItemSelected { get { return Theme.Sel; } }
        public override Color MenuItemSelectedGradientBegin { get { return Theme.Sel; } }
        public override Color MenuItemSelectedGradientEnd { get { return Theme.Sel; } }
        public override Color ImageMarginGradientBegin { get { return Theme.Panel; } }
        public override Color ImageMarginGradientMiddle { get { return Theme.Panel; } }
        public override Color ImageMarginGradientEnd { get { return Theme.Panel; } }
        public override Color SeparatorDark { get { return Theme.Border; } }
        public override Color SeparatorLight { get { return Theme.Border; } }
    }

    // Generic owner-drawn look for the simple lists on the pages.
    public static class ListStyle
    {
        public static void Attach(ListView lv)
        {
            lv.View = View.Details;
            lv.FullRowSelect = true;
            lv.HideSelection = false;
            lv.OwnerDraw = true;
            lv.HeaderStyle = ColumnHeaderStyle.Nonclickable;
            lv.DrawColumnHeader += DrawHeader;
            lv.DrawItem += delegate(object s, DrawListViewItemEventArgs e) { };
            lv.DrawSubItem += DrawSub;
            lv.ClientSizeChanged += delegate { FitLast(lv); };
            lv.HandleCreated += delegate { FitLast(lv); };
        }

        // The last column takes the remaining width, so no light header strip is left on the right.
        static void FitLast(ListView lv)
        {
            if (lv.Columns.Count == 0) return;
            int used = 0;
            for (int i = 0; i < lv.Columns.Count - 1; i++) used += lv.Columns[i].Width;
            int w = lv.ClientSize.Width - used;
            if (w < 40) w = 40;
            ColumnHeader last = lv.Columns[lv.Columns.Count - 1];
            if (last.Width != w) last.Width = w;
        }

        static void DrawHeader(object sender, DrawListViewColumnHeaderEventArgs e)
        {
            using (SolidBrush b = new SolidBrush(Theme.Panel)) e.Graphics.FillRectangle(b, e.Bounds);
            using (Pen p = new Pen(Theme.Border)) e.Graphics.DrawLine(p, e.Bounds.Left, e.Bounds.Bottom - 1, e.Bounds.Right, e.Bounds.Bottom - 1);
            TextRenderer.DrawText(e.Graphics, e.Header.Text, Theme.Bold, Rectangle.Inflate(e.Bounds, -6, 0), Theme.Muted,
                TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
        }

        static void DrawSub(object sender, DrawListViewSubItemEventArgs e)
        {
            Color bg = e.Item.Selected ? Theme.Sel : (e.ItemIndex % 2 == 0 ? Theme.Panel2 : Theme.Panel);
            using (SolidBrush b = new SolidBrush(bg)) e.Graphics.FillRectangle(b, e.Bounds);
            TextRenderer.DrawText(e.Graphics, e.SubItem.Text, Theme.Base, Rectangle.Inflate(e.Bounds, -6, 0), e.Item.ForeColor,
                TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.EndEllipsis | TextFormatFlags.NoPrefix);
        }
    }

    // Small factory helpers so the page code stays readable.
    public static class Ui
    {
        public static readonly ToolTip Tips = MakeTips();

        static ToolTip MakeTips()
        {
            ToolTip t = new ToolTip();
            t.OwnerDraw = true;
            t.InitialDelay = 250;
            t.ReshowDelay = 100;
            t.AutoPopDelay = 30000;
            t.ShowAlways = true;
            t.Popup += TipPopup;
            t.Draw += TipDraw;
            return t;
        }

        static void TipPopup(object sender, PopupEventArgs e)
        {
            ToolTip t = (ToolTip)sender;
            string text = e.AssociatedControl == null ? "" : t.GetToolTip(e.AssociatedControl);
            Size sz = TextRenderer.MeasureText(text, Theme.Base, new Size(360, 0), TextFormatFlags.WordBreak | TextFormatFlags.NoPadding);
            e.ToolTipSize = new Size(sz.Width + 26, sz.Height + 20);
        }

        static void TipDraw(object sender, DrawToolTipEventArgs e)
        {
            using (SolidBrush b = new SolidBrush(Theme.Panel2)) e.Graphics.FillRectangle(b, e.Bounds);
            using (Pen p = new Pen(Theme.Accent)) e.Graphics.DrawRectangle(p, 0, 0, e.Bounds.Width - 1, e.Bounds.Height - 1);
            TextRenderer.DrawText(e.Graphics, e.ToolTipText, Theme.Base, new Rectangle(13, 10, e.Bounds.Width - 26, e.Bounds.Height - 20), Theme.Text,
                TextFormatFlags.WordBreak | TextFormatFlags.NoPadding);
        }

        public static Label Lbl(string text, string tag)
        {
            Label l = new Label();
            l.Text = Lang.T(text);   // labels translate centrally too (dynamic text simply has no entry)
            l.AutoSize = true;
            l.Tag = tag;
            l.Font = tag == "section" ? Theme.Bold : (tag == "muted" ? Theme.Small : (tag == "title" ? Theme.Big : Theme.Base));
            return l;
        }

        // Fixed-width caption in front of a control, so inputs line up.
        public static Label Fld(string text, int width)
        {
            Label l = Lbl(text, "");
            l.AutoSize = false;
            l.Width = width;
            l.Height = 22;
            l.TextAlign = ContentAlignment.MiddleLeft;
            return l;
        }

        public static RoundButton Btn(string text, int width, EventHandler click, string kind)
        {
            RoundButton b = new RoundButton();
            b.Kind = kind ?? "";
            b.Tag = kind ?? "";
            b.Text = Lang.T(text);        // every button is translatable without touching call sites
            b.FitText(width);
            if (click != null) b.Click += click;
            return b;
        }

        public static RoundTextBox Txt(int width, string text)
        {
            RoundTextBox t = new RoundTextBox();
            t.Width = width;
            t.Text = text ?? "";
            return t;
        }

        public static NumericUpDown Num(int min, int max, int value, int width)
        {
            NumericUpDown n = new NumericUpDown();
            n.Minimum = min;
            n.Maximum = max;
            n.Value = Math.Max(min, Math.Min(max, value));
            n.Width = width;
            n.Font = Theme.Base;
            return n;
        }

        public static CheckBox Chk(string text, bool value, string tip)
        {
            CheckBox c = new CheckBox();
            c.Text = Lang.T(text);
            c.AutoSize = true;
            c.Checked = value;
            c.Font = Theme.Base;
            if (!string.IsNullOrEmpty(tip)) Tips.SetToolTip(c, Lang.T(tip));
            return c;
        }

        public static RadioButton Rad(string text, bool value, string tip)
        {
            RadioButton r = new RadioButton();
            r.Text = Lang.T(text);
            r.AutoSize = true;
            r.Checked = value;
            r.Font = Theme.Base;
            if (!string.IsNullOrEmpty(tip)) Tips.SetToolTip(r, Lang.T(tip));
            return r;
        }

        public static DarkCombo Cmb(int width, params string[] items)
        {
            DarkCombo c = new DarkCombo();
            c.Width = width;
            foreach (string s in items) c.Items.Add(s);
            if (c.Items.Count > 0) c.SelectedIndex = 0;
            return c;
        }

        public static ContextMenuStrip Menu()
        {
            ContextMenuStrip m = new ContextMenuStrip();
            m.Renderer = new ToolStripProfessionalRenderer(new DarkColors());
            m.BackColor = Theme.Panel;
            m.ForeColor = Theme.Text;
            m.Font = Theme.Base;
            return m;
        }

        public static ToolStripMenuItem Item(string text, EventHandler click)
        {
            ToolStripMenuItem i = new ToolStripMenuItem(Lang.T(text));
            i.BackColor = Theme.Panel;
            i.ForeColor = Theme.Text;
            if (click != null) i.Click += click;
            return i;
        }
    }

    // Sequential top-to-bottom layout inside a scrolling panel.
    // Every function gets: its control(s), a round (i) with the long explanation, and one short line below.
    public class PageBuilder
    {
        public readonly Panel Host;
        public int Y = 16;
        public const int PadX = 22;
        public int Width;

        public PageBuilder(Panel host, int width)
        {
            Host = host;
            Width = width;
            host.AutoScroll = true;
        }

        public void Title(string title, string subtitle)
        {
            Label t = Ui.Lbl(Lang.T(title), "title");
            t.Location = new Point(PadX, Y);
            Host.Controls.Add(t);
            Y += 38;
            if (!string.IsNullOrEmpty(subtitle)) Note(subtitle);
        }

        public void Section(string text)
        {
            Y += 14;
            Panel bar = new Panel();          // small accent tab in front of the heading, for a bit of colour
            bar.Tag = "accent";
            bar.Size = new Size(4, 16);
            bar.Location = new Point(PadX, Y + 2);
            Host.Controls.Add(bar);
            Label l = Ui.Lbl(Lang.T(text), "section");
            l.Location = new Point(PadX + 12, Y);
            Host.Controls.Add(l);
            Y += 24;
            Panel line = new Panel();
            line.Tag = "line";
            line.Height = 1;
            line.Width = Width - PadX * 2;
            line.Location = new Point(PadX, Y);
            Host.Controls.Add(line);
            Y += 12;
        }

        // Plain wrapped paragraph (page subtitles and the rare free text).
        public Label Note(string text)
        {
            text = Lang.T(text);
            Label l = Ui.Lbl(text, "muted");
            l.AutoSize = false;
            l.Width = Width - PadX * 2;
            Size sz = TextRenderer.MeasureText(text, Theme.Small, new Size(l.Width, 10000), TextFormatFlags.WordBreak | TextFormatFlags.NoPadding);
            l.Height = sz.Height + 6;
            l.Location = new Point(PadX, Y);
            Host.Controls.Add(l);
            Y += l.Height + 4;
            return l;
        }

        int PlaceRow(Control[] cs, string tip)
        {
            int h = 0;
            foreach (Control c in cs) h = Math.Max(h, c.Height);
            InfoIcon icon = null;
            if (!string.IsNullOrEmpty(tip))
            {
                icon = new InfoIcon(Lang.T(tip));
                h = Math.Max(h, icon.Height);
            }
            int x = PadX;
            foreach (Control c in cs)
            {
                c.Location = new Point(x, Y + (h - c.Height) / 2);
                Host.Controls.Add(c);
                x += c.Width + 10;
            }
            if (icon != null)
            {
                icon.Location = new Point(x - 2, Y + (h - icon.Height) / 2);
                Host.Controls.Add(icon);
            }
            return h;
        }

        // Controls on one line, no description.
        public void Row(params Control[] cs)
        {
            Y += PlaceRow(cs, null) + 8;
        }

        // Controls on one line with an (i) hover explanation. The label underneath is GONE: the
        // tooltip already explains the option, a second line under every control was pure clutter.
        // shortText is only shown when there is no tooltip to carry the meaning.
        public void Opt(string shortText, string tip, params Control[] cs)
        {
            int h = PlaceRow(cs, tip);
            Y += h + 12;
            if (!string.IsNullOrEmpty(tip) || string.IsNullOrEmpty(shortText)) return;
            Label s = Ui.Lbl(Lang.T(shortText), "muted");
            s.AutoSize = false;
            s.AutoEllipsis = true;
            s.Width = Width - PadX * 2;
            s.Height = TextRenderer.MeasureText(" Agypj", Theme.Small, new Size(1000, 100),
                TextFormatFlags.SingleLine | TextFormatFlags.NoPadding).Height + 2;
            s.Location = new Point(PadX + 2, Y);
            Host.Controls.Add(s);
            Y += s.Height + 9;
        }

        // A row with an (i) but no description line.
        public void RowTip(string tip, params Control[] cs)
        {
            Y += PlaceRow(cs, tip) + 8;
        }

        // A short line of text with an (i) at its end.
        public void Hint(string shortText, string tip)
        {
            shortText = Lang.T(shortText);
            tip = Lang.T(tip);
            Label l = Ui.Lbl(shortText, "muted");
            l.Location = new Point(PadX + 2, Y + 2);
            Host.Controls.Add(l);
            int w = TextRenderer.MeasureText(shortText, Theme.Small).Width;
            InfoIcon icon = new InfoIcon(tip);
            icon.Location = new Point(PadX + 2 + w + 8, Y);
            Host.Controls.Add(icon);
            Y += 28;
        }

        public void Add(Control c)
        {
            c.Location = new Point(PadX, Y);
            Host.Controls.Add(c);
            Y += c.Height + 8;
        }

        public void Gap(int n) { Y += n; }
    }
}
