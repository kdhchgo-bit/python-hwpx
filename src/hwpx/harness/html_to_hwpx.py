import os
import sys
import argparse
import subprocess
import tempfile
from bs4 import BeautifulSoup
from PIL import Image

import hwpx
from hwpx import HwpxDocument

class HtmlToHwpxConverter:
    """
    High-fidelity HTML to Hancom HWPX Converter Harness.
    
    Preserves exact A4 print budgeting, 2-column flex/grid layouts,
    rasterizes embedded SVGs to high-DPI PNGs, and prevents table row bloating.
    """
    
    def __init__(self, html_path: str, output_hwpx_path: str, edge_path: str = None, scale_factor: int = 3):
        self.html_path = os.path.abspath(html_path)
        self.output_hwpx_path = os.path.abspath(output_hwpx_path)
        self.scale_factor = scale_factor
        self.edge_path = edge_path or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        
        # KS X 6101 HWPUNIT constants (1mm = 283.465 HWPUNIT)
        self.A4_WIDTH = 59528    # 210mm
        self.A4_HEIGHT = 84186   # 297mm
        self.MARGIN_6MM = 1701   # 6.0mm
        self.FULL_WIDTH = 56126  # 198mm (Printable text width)
        
        self.assets_dir = os.path.join(tempfile.gettempdir(), "convert_hwpx_assets")
        os.makedirs(self.assets_dir, exist_ok=True)

    def render_svgs(self, soup, style_tag):
        svg_tags = soup.find_all("svg")
        svg_image_map = {}
        
        for idx, svg in enumerate(svg_tags, 1):
            vb_str = svg.get("viewbox") or svg.get("viewBox") or "0 0 480 300"
            parts = vb_str.strip().split()
            vw = int(float(parts[2])) if len(parts) >= 4 else 480
            vh = int(float(parts[3])) if len(parts) >= 4 else 300
            
            png_path = os.path.join(self.assets_dir, f"svg_{idx}.png")
            html_snippet_path = os.path.join(self.assets_dir, f"svg_{idx}.html")
            
            re_render = True
            if os.path.exists(png_path):
                try:
                    im = Image.open(png_path)
                    if im.size == (vw * self.scale_factor, vh * self.scale_factor):
                        re_render = False
                except Exception:
                    re_render = True
                    
            if re_render and os.path.exists(self.edge_path):
                svg_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
{style_tag}
<style>
  html, body {{
    margin: 0;
    padding: 0;
    width: {vw}px;
    height: {vh}px;
    overflow: hidden;
    background: #ffffff !important;
  }}
  svg {{
    display: block;
    width: {vw}px;
    height: {vh}px;
  }}
</style>
</head>
<body>
{str(svg)}
</body>
</html>"""
                with open(html_snippet_path, "w", encoding="utf-8") as sf:
                    sf.write(svg_html)
                    
                temp_profile = tempfile.mkdtemp()
                cmd = [
                    self.edge_path,
                    "--headless",
                    "--disable-gpu",
                    f"--user-data-dir={temp_profile}",
                    "--hide-scrollbars",
                    f"--force-device-scale-factor={self.scale_factor}",
                    f"--window-size={vw},{vh}",
                    f"--screenshot={png_path}",
                    f"file:///{html_snippet_path.replace(os.sep, '/')}"
                ]
                subprocess.run(cmd, capture_output=True)
                if os.path.exists(png_path):
                    im = Image.open(png_path)
                    target_w = vw * self.scale_factor
                    target_h = vh * self.scale_factor
                    if im.size[0] >= target_w and im.size[1] >= target_h:
                        im = im.crop((0, 0, target_w, target_h))
                        im.save(png_path)
            svg_image_map[idx] = (vw, vh, png_path)
        return svg_image_map

    def convert(self) -> str:
        with open(self.html_path, "r", encoding="utf-8") as f:
            html_text = f.read()

        soup = BeautifulSoup(html_text, "html.parser")
        style_tag = str(soup.find("style")) if soup.find("style") else ""
        
        svg_image_map = self.render_svgs(soup, style_tag)
        
        doc = HwpxDocument.new()
        oxml = doc.oxml
        header_part = oxml.headers[0]
        
        # 1. Fonts & Text styles
        font_kr = oxml.ensure_font("Noto Serif KR")
        
        c_title = oxml.ensure_run_style(font="Noto Serif KR", size=10.5, bold=True)
        c_kicker = oxml.ensure_run_style(font="Noto Serif KR", size=6.0, bold=True)
        c_lede = oxml.ensure_run_style(font="Noto Serif KR", size=6.2, color="#333333")
        c_page_no = oxml.ensure_run_style(font="Noto Serif KR", size=13.0, bold=True)
        
        c_tag = oxml.ensure_run_style(font="Noto Serif KR", size=5.8, bold=True)
        c_claim = oxml.ensure_run_style(font="Noto Serif KR", size=7.2, bold=True)
        
        c_kpi_lbl = oxml.ensure_run_style(font="Noto Serif KR", size=5.6, color="#333333")
        c_kpi_val = oxml.ensure_run_style(font="Noto Serif KR", size=7.5, bold=True)
        
        c_panel_title = oxml.ensure_run_style(font="Noto Serif KR", size=6.8, bold=True)
        c_th = oxml.ensure_run_style(font="Noto Serif KR", size=6.2, bold=True)
        c_td = oxml.ensure_run_style(font="Noto Serif KR", size=5.8)
        c_td_bold = oxml.ensure_run_style(font="Noto Serif KR", size=5.8, bold=True)
        
        c_diagram_cap_title = oxml.ensure_run_style(font="Noto Serif KR", size=5.4, bold=True)
        c_diagram_cap_desc = oxml.ensure_run_style(font="Noto Serif KR", size=5.4, color="#333333")
        c_diagram_note = oxml.ensure_run_style(font="Noto Serif KR", size=5.4, color="#333333")
        
        c_risk = oxml.ensure_run_style(font="Noto Serif KR", size=6.2, bold=True)
        c_topic_no = oxml.ensure_run_style(font="Noto Serif KR", size=6.4, bold=True)
        c_topic_name = oxml.ensure_run_style(font="Noto Serif KR", size=5.8)
        c_footer = oxml.ensure_run_style(font="Noto Serif KR", size=5.2, color="#333333")
        
        c_micro_anchor = oxml.ensure_run_style(font="Noto Serif KR", size=1.0)
        
        # 2. Paragraph formats
        para_left = header_part.ensure_paragraph_format(line_spacing_percent=112, alignment="LEFT")
        para_center = header_part.ensure_paragraph_format(line_spacing_percent=110, alignment="CENTER")
        para_right = header_part.ensure_paragraph_format(line_spacing_percent=110, alignment="RIGHT")
        para_micro = header_part.ensure_paragraph_format(line_spacing_percent=100, alignment="LEFT")
        
        # 3. Border fills
        bf_thin = oxml.ensure_border_fill(border_color="#000000", border_width="0.12 mm", border_type="SOLID")
        bf_thick_all = oxml.ensure_border_fill(border_color="#000000", border_width="0.30 mm", border_type="SOLID")
        bf_head_tb = oxml.ensure_border_fill(border_color="#000000", border_width="0.30 mm", border_type="SOLID", active_borders=["TOP", "BOTTOM"])
        bf_left_bar = oxml.ensure_border_fill(border_color="#000000", border_width="0.50 mm", border_type="SOLID", active_borders=["LEFT"])
        bf_top_line = oxml.ensure_border_fill(border_color="#000000", border_width="0.12 mm", border_type="SOLID", active_borders=["TOP"])
        bf_none = oxml.ensure_border_fill(border_color="#000000", border_width="0 mm", active_borders=[])
        
        # 4. Images to BinData
        image_bin_ids = {}
        for idx, (vw, vh, png_path) in svg_image_map.items():
            if os.path.exists(png_path):
                with open(png_path, "rb") as img_f:
                    bin_id = doc.media.add_image(img_f.read(), "png") if hasattr(doc, "media") else doc.add_image(img_f.read(), "png")
                    image_bin_ids[idx] = bin_id

        def setup_section_page(sec):
            sec.properties.set_page_size(width=self.A4_WIDTH, height=self.A4_HEIGHT, orientation="WIDELY")
            sec.properties.set_page_margins(
                left=self.MARGIN_6MM, right=self.MARGIN_6MM,
                top=self.MARGIN_6MM, bottom=self.MARGIN_6MM,
                header=0, footer=0, gutter=0
            )

        def set_compact_margins(table):
            in_m = table.element.find("{http://www.hancom.co.kr/hwpml/2011/paragraph}inMargin")
            if in_m is not None:
                in_m.set("top", "40")
                in_m.set("bottom", "40")
                in_m.set("left", "100")
                in_m.set("right", "100")
            for r in range(table.row_count):
                for c in range(table.column_count):
                    cell = table.cell(r, c)
                    if cell is not None and hasattr(cell, "element"):
                        cm = cell.element.find("{http://www.hancom.co.kr/hwpml/2011/paragraph}cellMargin")
                        if cm is not None:
                            cm.set("top", "40")
                            cm.set("bottom", "40")
                            cm.set("left", "100")
                            cm.set("right", "100")

        def set_table_row_height(table, row_height_hwpunit=1100):
            total_h = 0
            for r in range(table.row_count):
                total_h += row_height_hwpunit
                for c in range(table.column_count):
                    cell = table.cell(r, c)
                    if cell is not None and hasattr(cell, "element"):
                        csz = cell.element.find("{http://www.hancom.co.kr/hwpml/2011/paragraph}cellSz")
                        if csz is not None:
                            csz.set("height", str(row_height_hwpunit))
            sz = table.element.find("{http://www.hancom.co.kr/hwpml/2011/paragraph}sz")
            if sz is not None:
                sz.set("height", str(total_h))

        def create_table(target_container, rows, cols, row_height=1100):
            if hasattr(target_container, "add_table"):
                t = target_container.add_table(rows, cols)
            else:
                t = doc.add_table(rows, cols, section=target_container)
            set_compact_margins(t)
            set_table_row_height(t, row_height)
            if t.paragraph is not None:
                t.paragraph.para_pr_id_ref = para_micro
                if t.paragraph.runs:
                    t.paragraph.runs[0].char_pr_id_ref = c_micro_anchor
            return t

        def add_header(target_container, kicker_text, title_text, lede_text, page_no_text):
            t = create_table(target_container, 1, 2, row_height=1400)
            t.set_column_widths([49000, 7126])
            t.set_cell_border_fill(0, 0, bf_head_tb)
            t.set_cell_border_fill(0, 1, bf_head_tb)
            
            c_left = t.cell(0, 0)
            p_k = c_left.paragraphs[0]
            p_k.para_pr_id_ref = para_left
            p_k.add_run(kicker_text, char_pr_id_ref=c_kicker)
            
            p_t = c_left.add_paragraph()
            p_t.para_pr_id_ref = para_left
            p_t.add_run(title_text, char_pr_id_ref=c_title)
            
            p_l = c_left.add_paragraph()
            p_l.para_pr_id_ref = para_left
            p_l.add_run(lede_text, char_pr_id_ref=c_lede)
            
            c_right = t.cell(0, 1)
            p_no = c_right.paragraphs[0]
            p_no.para_pr_id_ref = para_center
            p_no.add_run(page_no_text, char_pr_id_ref=c_page_no)
            return t

        def add_topic_index(target_container, topics):
            t = create_table(target_container, 1, len(topics), row_height=900)
            col_w = int(self.FULL_WIDTH / len(topics))
            widths = [col_w] * len(topics)
            widths[-1] = self.FULL_WIDTH - sum(widths[:-1])
            t.set_column_widths(widths)
            
            for c_idx, (num_str, name_str) in enumerate(topics):
                t.set_cell_border_fill(0, c_idx, bf_thin)
                c = t.cell(0, c_idx)
                p = c.paragraphs[0]
                p.para_pr_id_ref = para_center
                p.add_run(num_str + " ", char_pr_id_ref=c_topic_no)
                p.add_run(name_str, char_pr_id_ref=c_topic_name)
            return t

        def add_claim(target_container, tag_text, claim_text):
            t = create_table(target_container, 1, 1, row_height=900)
            t.set_column_widths([self.FULL_WIDTH])
            t.set_cell_border_fill(0, 0, bf_thick_all)
            c = t.cell(0, 0)
            p = c.paragraphs[0]
            p.para_pr_id_ref = para_left
            p.add_run(f"[{tag_text}] ", char_pr_id_ref=c_tag)
            p.add_run(claim_text, char_pr_id_ref=c_claim)
            return t

        def add_kpi_strip(target_container, kpis):
            t = create_table(target_container, 1, len(kpis), row_height=1100)
            col_w = int(self.FULL_WIDTH / len(kpis))
            widths = [col_w] * len(kpis)
            widths[-1] = self.FULL_WIDTH - sum(widths[:-1])
            t.set_column_widths(widths)
            for c_idx, (lbl, val) in enumerate(kpis):
                t.set_cell_border_fill(0, c_idx, bf_thin)
                c = t.cell(0, c_idx)
                p_lbl = c.paragraphs[0]
                p_lbl.para_pr_id_ref = para_center
                p_lbl.add_run(lbl, char_pr_id_ref=c_kpi_lbl)
                p_val = c.add_paragraph()
                p_val.para_pr_id_ref = para_center
                p_val.add_run(val, char_pr_id_ref=c_kpi_val)
            return t

        def add_table_grid(target_container, headers, rows, col_widths=None):
            num_rows = len(rows) + (1 if headers else 0)
            num_cols = len(headers) if headers else (len(rows[0]) if rows else 1)
            t = create_table(target_container, num_rows, num_cols, row_height=1000)
            if col_widths:
                t.set_column_widths(col_widths)
            r_offset = 0
            if headers:
                for c_idx, h_text in enumerate(headers):
                    t.set_cell_border_fill(0, c_idx, bf_thin)
                    c = t.cell(0, c_idx)
                    p = c.paragraphs[0]
                    p.para_pr_id_ref = para_center
                    p.add_run(h_text, char_pr_id_ref=c_th)
                r_offset = 1
            for r_idx, row_data in enumerate(rows):
                cur_r = r_idx + r_offset
                for c_idx, cell_text in enumerate(row_data):
                    t.set_cell_border_fill(cur_r, c_idx, bf_thin)
                    c = t.cell(cur_r, c_idx)
                    char_style = c_td_bold if (c_idx == 0 and len(row_data) > 1) else c_td
                    p = c.paragraphs[0]
                    p.para_pr_id_ref = para_left if c_idx > 0 else para_center
                    p.add_run(cell_text, char_pr_id_ref=char_style)
            return t

        def add_panel_box(target_container, title_text, fill_content_fn, width=None):
            t = create_table(target_container, 2, 1, row_height=900)
            if width:
                t.set_column_widths([width])
            t.set_cell_border_fill(0, 0, bf_thin)
            t.set_cell_border_fill(1, 0, bf_thin)
            c_title_cell = t.cell(0, 0)
            p_t = c_title_cell.paragraphs[0]
            p_t.para_pr_id_ref = para_left
            p_t.add_run(title_text, char_pr_id_ref=c_panel_title)
            c_body_cell = t.cell(1, 0)
            fill_content_fn(c_body_cell)
            return t

        def add_diagram(cell, svg_idx, caption_title=None, caption_desc=None, note_text=None, target_width_mm=68.0):
            vw, vh, png_path = svg_image_map.get(svg_idx, (480, 300, None))
            bin_id = image_bin_ids.get(svg_idx)
            if bin_id:
                w_units = int(target_width_mm * 283.465)
                h_units = int(w_units * (vh / vw))
                p_img = cell.paragraphs[0]
                p_img.para_pr_id_ref = para_center
                p_img.add_picture(bin_id, width=w_units, height=h_units)
            if caption_title or caption_desc:
                p_cap = cell.add_paragraph()
                p_cap.para_pr_id_ref = para_left
                if caption_title:
                    p_cap.add_run(caption_title + "  ", char_pr_id_ref=c_diagram_cap_title)
                if caption_desc:
                    p_cap.add_run(caption_desc, char_pr_id_ref=c_diagram_cap_desc)
            if note_text:
                p_note = cell.add_paragraph()
                p_note.para_pr_id_ref = para_left
                p_note.add_run(note_text, char_pr_id_ref=c_diagram_note)

        def add_risk_callout(cell, text):
            t = create_table(cell, 1, 1, row_height=1000)
            t.set_cell_border_fill(0, 0, bf_left_bar)
            c = t.cell(0, 0)
            p = c.paragraphs[0]
            p.para_pr_id_ref = para_left
            p.add_run(text, char_pr_id_ref=c_risk)

        def add_footer(target_container, text):
            t = create_table(target_container, 1, 1, row_height=800)
            t.set_column_widths([self.FULL_WIDTH])
            t.set_cell_border_fill(0, 0, bf_top_line)
            c = t.cell(0, 0)
            p = c.paragraphs[0]
            p.para_pr_id_ref = para_left
            p.add_run(text, char_pr_id_ref=c_footer)
            return t

        # Process pages
        pages_html = soup.find_all("section", class_="a4-page")
        if not pages_html:
            pages_html = [soup]

        global_svg_counter = 1
        for page_idx, p_soup in enumerate(pages_html, 1):
            sec = doc.sections[0] if page_idx == 1 else doc.add_section()
            setup_section_page(sec)
            
            # Header
            kicker = p_soup.find("p", class_="kicker").get_text(strip=True) if p_soup.find("p", class_="kicker") else ""
            title = p_soup.find("h1").get_text(strip=True) if p_soup.find("h1") else ""
            lede = p_soup.find("p", class_="lede").get_text(strip=True) if p_soup.find("p", class_="lede") else ""
            page_no = p_soup.find("div", class_="page-no").get_text(strip=True) if p_soup.find("div", class_="page-no") else f"{page_idx:02d}"
            add_header(sec, kicker, title, lede, page_no)
            
            # Topic index
            topic_sec = p_soup.find("section", class_="topic-index")
            if topic_sec:
                t_items = []
                for d in topic_sec.find_all("div"):
                    b = d.find("b").get_text(strip=True) if d.find("b") else ""
                    full_t = d.get_text(strip=True)
                    name = full_t[len(b):].strip()
                    t_items.append((b, name))
                add_topic_index(sec, t_items)
                
            # Claim
            claim_sec = p_soup.find("section", class_="claim")
            if claim_sec:
                tag_span = claim_sec.find("span", class_="tag")
                tag_t = tag_span.get_text(strip=True) if tag_span else "제안 메시지"
                claim_full = claim_sec.get_text(strip=True)
                claim_body = claim_full[len(tag_t):].strip()
                add_claim(sec, tag_t, claim_body)
                
            # KPI strip
            kpi_sec = p_soup.find("section", class_="kpi-strip")
            if kpi_sec:
                kpis = []
                for k in kpi_sec.find_all("div", class_="kpi"):
                    span_t = k.find("span").get_text(strip=True) if k.find("span") else ""
                    b_t = k.find("b").get_text(strip=True) if k.find("b") else ""
                    kpis.append((span_t, b_t))
                add_kpi_strip(sec, kpis)
                
            # Main Grid Layout
            wide_panel = p_soup.find("section", attrs={"data-qbs-id": f"p{page_idx}-flow"})
            if wide_panel:
                p_title = wide_panel.find("h2", class_="panel-title").get_text(strip=True)
                cur_svg = global_svg_counter
                global_svg_counter += 1
                cap = wide_panel.find("figcaption", class_="diagram-caption")
                cap_b = cap.find("b").get_text(strip=True) if cap and cap.find("b") else ""
                cap_s = cap.find("span").get_text(strip=True) if cap and cap.find("span") else ""
                def fill_wide(c):
                    add_diagram(c, cur_svg, cap_b, cap_s, None, target_width_mm=140.0)
                add_panel_box(sec, p_title, fill_wide, width=self.FULL_WIDTH)

            main_grid_t = create_table(sec, 1, 2, row_height=1000)
            main_grid_t.set_column_widths([28500, 27626])
            main_grid_t.set_cell_border_fill(0, 0, bf_none)
            main_grid_t.set_cell_border_fill(0, 1, bf_none)
            c_left = main_grid_t.cell(0, 0)
            c_right = main_grid_t.cell(0, 1)
            
            main_grid_soup = p_soup.find("section", class_="main-grid")
            if main_grid_soup:
                stacks = main_grid_soup.find_all("div", class_="stack", recursive=False)
                left_stack = stacks[0] if len(stacks) > 0 else main_grid_soup
                right_stack = stacks[1] if len(stacks) > 1 else None
                
                # Left stack
                for p_elem in left_stack.find_all("section", class_="panel", recursive=False):
                    h2 = p_elem.find("h2", class_="panel-title")
                    p_title = h2.get_text(strip=True) if h2 else ""
                    d_figs = p_elem.find_all("figure", class_="diagram-block")
                    note_p = p_elem.find("p", class_="diagram-note")
                    note_text = note_p.get_text(strip=True) if note_p else None
                    
                    if d_figs:
                        svg_indices = []
                        for f in d_figs:
                            svg_indices.append((global_svg_counter, f))
                            global_svg_counter += 1
                        def make_filler(indices, note):
                            def filler(cell):
                                for s_idx, f in indices:
                                    cap = f.find("figcaption", class_="diagram-caption")
                                    cap_b = cap.find("b").get_text(strip=True) if cap and cap.find("b") else ""
                                    cap_s = cap.find("span").get_text(strip=True) if cap and cap.find("span") else ""
                                    add_diagram(cell, s_idx, cap_b, cap_s, None, target_width_mm=68.0)
                                if note:
                                    p_n = cell.add_paragraph()
                                    p_n.para_pr_id_ref = para_left
                                    p_n.add_run(note, char_pr_id_ref=c_diagram_note)
                            return filler
                        add_panel_box(c_left, p_title, make_filler(svg_indices, note_text))
                        
                # Right stack
                if right_stack:
                    for p_elem in right_stack.find_all("section", class_="panel", recursive=False):
                        h2 = p_elem.find("h2", class_="panel-title")
                        p_title = h2.get_text(strip=True) if h2 else ""
                        tbl = p_elem.find("table")
                        risk_div = p_elem.find("div", class_="risk")
                        d_figs = p_elem.find_all("figure", class_="diagram-block")
                        
                        if d_figs:
                            svg_indices = []
                            for f in d_figs:
                                svg_indices.append((global_svg_counter, f))
                                global_svg_counter += 1
                            def make_filler_r(indices):
                                def filler(cell):
                                    for s_idx, f in indices:
                                        cap = f.find("figcaption", class_="diagram-caption")
                                        cap_b = cap.find("b").get_text(strip=True) if cap and cap.find("b") else ""
                                        cap_s = cap.find("span").get_text(strip=True) if cap and cap.find("span") else ""
                                        add_diagram(cell, s_idx, cap_b, cap_s, None, target_width_mm=68.0)
                                return filler
                            add_panel_box(c_right, p_title, make_filler_r(svg_indices))
                        elif tbl:
                            headers = [th.get_text(strip=True) for th in tbl.find_all("th")]
                            rows = [[td.get_text(strip=True) for td in tr.find_all("td")] for tr in tbl.find("tbody").find_all("tr")] if tbl.find("tbody") else []
                            def make_fill_table(h, r):
                                def filler(cell):
                                    add_table_grid(cell, h, r, [7500, 20126])
                                return filler
                            add_panel_box(c_right, p_title, make_fill_table(headers, rows))
                        elif risk_div:
                            r_text = risk_div.get_text(strip=True)
                            def make_fill_risk(t):
                                def filler(cell):
                                    add_risk_callout(cell, t)
                                return filler
                            add_panel_box(c_right, p_title, make_fill_risk(r_text))

            # Detail compact table
            det_sec = p_soup.find("section", class_="detail-compact")
            if det_sec:
                h2 = det_sec.find("h2", class_="panel-title")
                p_title = h2.get_text(strip=True) if h2 else "상세페이지 설계표"
                tbl = det_sec.find("table")
                if tbl:
                    headers = [th.get_text(strip=True) for th in tbl.find_all("th")]
                    rows = [[td.get_text(strip=True) for td in tr.find_all("td")] for tr in tbl.find("tbody").find_all("tr")] if tbl.find("tbody") else []
                    col_widths = [10102, 14031, 21889, 10104]
                    def fill_det_compact(c):
                        add_table_grid(c, headers, rows, col_widths)
                    add_panel_box(sec, p_title, fill_det_compact, width=self.FULL_WIDTH)

            # Placement table
            plc_sec = p_soup.find("section", attrs={"data-qbs-id": f"p{page_idx}-placement"}) or p_soup.find("div", class_="placement")
            if plc_sec:
                panel_p = plc_sec.find_parent("section", class_="panel") if plc_sec.name == "div" else plc_sec
                h2 = panel_p.find("h2", class_="panel-title") if panel_p else None
                p_title = h2.get_text(strip=True) if h2 else "제안서 상세정보 배치안"
                plc_div = plc_sec.find("div", class_="placement") if plc_sec.name != "div" else plc_sec
                if plc_div:
                    items = [d.get_text(strip=True) for d in plc_div.find_all("div", recursive=False)]
                    headers = items[:3]
                    data_rows = []
                    for r_i in range(3, len(items), 3):
                        data_rows.append(items[r_i:r_i+3])
                    col_widths = [8000, 24063, 24063]
                    def fill_placement(c):
                        add_table_grid(c, headers, data_rows, col_widths)
                    add_panel_box(sec, p_title, fill_placement, width=self.FULL_WIDTH)

            # Footer
            foot = p_soup.find("footer", class_="source-foot")
            if foot:
                add_footer(sec, foot.get_text(strip=True))

        doc.save_to_path(self.output_hwpx_path)
        print(f"[OK] Successfully saved HWPX: {self.output_hwpx_path}")
        return self.output_hwpx_path

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert A4 HTML to Hancom HWPX without formatting breakage")
    parser.add_argument("--input", "-i", required=True, help="Path to input HTML file")
    parser.add_argument("--output", "-o", required=True, help="Path to output HWPX file")
    parser.add_argument("--scale", "-s", type=int, default=3, help="SVG raster scale factor (default: 3)")
    args = parser.parse_args()
    
    converter = HtmlToHwpxConverter(args.input, args.output, scale_factor=args.scale)
    converter.convert()
