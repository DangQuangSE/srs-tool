import os
import sys

# Reconfigure stdout/stderr to UTF-8 for Windows console log redirection
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except:
        pass

import re
import subprocess

# Auto-install python-docx if missing
try:
    import docx
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_ALIGN_VERTICAL
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
except ImportError:
    print("[Builder] Package 'python-docx' is missing. Auto-installing...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
        import docx
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_ALIGN_VERTICAL
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        print("[Builder] 'python-docx' installed successfully!")
    except Exception as e:
        print(f"[Error] Failed to install python-docx: {e}")
        sys.exit(1)

# Auto-install deep-translator if missing
try:
    from deep_translator import GoogleTranslator
except ImportError:
    print("[Builder] Package 'deep-translator' is missing. Auto-installing...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "deep-translator"])
        from deep_translator import GoogleTranslator
        print("[Builder] 'deep-translator' installed successfully!")
    except Exception as e:
        print(f"[Warning] Failed to install deep-translator: {e}. Translation will be unavailable.")
        GoogleTranslator = None

# ==========================================
# XML HELPER FUNCTIONS FOR WORD AESTHETICS
# ==========================================

def set_cell_background(cell, color_hex):
    """Sets the background color of a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets inner padding/margins of a table cell (values in dxa: 20 dxa = 1 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m_type, m_val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m_type}')
        node.set(qn('w:w'), str(m_val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_borders(cell, top="CCCCCC", bottom="CCCCCC", left=None, right=None, left_sz="4"):
    """Applies thin custom colored borders to a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    
    borders = {
        'top': top,
        'bottom': bottom,
        'left': left,
        'right': right
    }
    
    for side, color in borders.items():
        if color:
            b_el = OxmlElement(f'w:{side}')
            b_el.set(qn('w:val'), 'single')
            b_el.set(qn('w:sz'), left_sz if side == 'left' else '4')  # sz is in 1/8 pt
            b_el.set(qn('w:space'), '0')
            b_el.set(qn('w:color'), color)
            tcBorders.append(b_el)
        else:
            b_el = OxmlElement(f'w:{side}')
            b_el.set(qn('w:val'), 'nil')
            tcBorders.append(b_el)
            
    tcPr.append(tcBorders)


# ==========================================
# PARSING & FORMATTING IMPLEMENTATION
# ==========================================

def add_inline_formatting(paragraph, text, force_italic=False, text_color=None):
    """Parses basic inline styles (**bold**, *italic*, `code`) and adds them to a paragraph."""
    # Split text by matching segments
    # Pattern detects bold (**), italic (*), and inline code (`)
    pattern = re.compile(r'(\*\*\*.*?\*\*\*|\*\*.*?\*\*|\*.*?\*|`.*?`)')
    parts = pattern.split(text)

    for part in parts:
        if not part:
            continue
        
        run = paragraph.add_run()
        if text_color:
            run.font.color.rgb = text_color
            
        if part.startswith('***') and part.endswith('***'):
            run.text = part[3:-3]
            run.bold = True
            run.italic = True
        elif part.startswith('**') and part.endswith('**'):
            run.text = part[2:-2]
            run.bold = True
            if force_italic:
                run.italic = True
        elif part.startswith('*') and part.endswith('*'):
            run.text = part[1:-1]
            run.italic = True
        elif part.startswith('`') and part.endswith('`'):
            run.text = part[1:-1]
            run.font.name = 'Consolas'
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(239, 68, 68) # red tint for code inline
            run.font.bold = False
            if force_italic:
                run.italic = True
        else:
            run.text = part
            if force_italic:
                run.italic = True

def write_blockquote(doc, text):
    """Draws a blockquote as a single-cell shaded table with a thick left border."""
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    
    # Light slate/blue background (#F8FAFC)
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
    # Indigo left border (thick: 24 sz = 3pt), remove others
    set_cell_borders(cell, top=None, bottom=None, left="6366F1", right=None, left_sz="24")
    
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(0)
    
    # Text is slate grey and italicized
    add_inline_formatting(p, text, force_italic=True, text_color=RGBColor(75, 85, 99))

def write_horizontal_rule(doc):
    """Draws a thin horizontal line as a separator."""
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    
    # Slate grey divider color
    set_cell_background(cell, "E2E8F0")
    # Tiny height
    tr = table.rows[0]._tr
    trPr = tr.get_or_add_trPr()
    trHeight = OxmlElement('w:trHeight')
    trHeight.set(qn('w:val'), '15') # very thin
    trHeight.set(qn('w:hRule'), 'exact')
    trPr.append(trHeight)
    # Remove borders
    set_cell_borders(cell, top=None, bottom=None, left=None, right=None)
    
    # Space after rule
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)

def build_cover_page(doc, config):
    """Draws a premium cover page with a clean minimalist branding style."""
    title = config.get("title", "Document Title")
    subtitle = config.get("subtitle", "")
    version = config.get("version", "v1.0.0")
    author = config.get("author", "")
    date = config.get("date", "")
    language = config.get("language", "en")

    if language == "vi":
        try:
            from deep_translator import GoogleTranslator
            if GoogleTranslator is not None:
                translator = GoogleTranslator(source='en', target='vi')
                if title and title != "Software Requirements Specification":
                    title = translator.translate(title)
                elif title == "Software Requirements Specification":
                    title = "Đặc tả Yêu cầu Phần mềm"
                if subtitle:
                    subtitle = translator.translate(subtitle)
                if date:
                    date = translator.translate(date)
        except Exception as e:
            print(f"[Builder] Warning: Cover page translation failed: {e}")

    # Top Spacer
    for _ in range(5):
        doc.add_paragraph()

    # Title
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title_run = title_p.add_run(title)
    title_run.font.name = 'Segoe UI'
    title_run.font.size = Pt(32)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(30, 58, 138) # Dark Navy #1e3a8a

    # Subtitle
    if subtitle:
        sub_p = doc.add_paragraph()
        sub_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        sub_run = sub_p.add_run(subtitle)
        sub_run.font.name = 'Segoe UI'
        sub_run.font.size = Pt(16)
        sub_run.font.color.rgb = RGBColor(99, 102, 241) # Brand Indigo #6366f1
        
        # Add slight spacing
        sub_p.paragraph_format.space_after = Pt(24)

    # Decorative colored horizontal bar
    bar_table = doc.add_table(rows=1, cols=1)
    bar_table.autofit = False
    bar_cell = bar_table.cell(0, 0)
    set_cell_background(bar_cell, "6366F1") # Indigo hex color
    bar_cell.width = Inches(6.5)
    # thin height bar
    tr = bar_table.rows[0]._tr
    trPr = tr.get_or_add_trPr()
    trHeight = OxmlElement('w:trHeight')
    trHeight.set(qn('w:val'), '80') # tiny height
    trHeight.set(qn('w:hRule'), 'exact')
    trPr.append(trHeight)
    
    # Bottom Spacing before metadata
    for _ in range(8):
        doc.add_paragraph()

    # Metadata Panel (using a borderless 2-column table)
    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.autofit = True
    
    if language == "vi":
        labels = [
            ("Người thực hiện:", author),
            ("Phiên bản:", version),
            ("Ngày:", date),
            ("Bảo mật:", "Lưu hành nội bộ")
        ]
    else:
        labels = [
            ("Prepared By:", author),
            ("Version:", version),
            ("Date:", date),
            ("Classification:", "Internal Use Only")
        ]
    
    for i, (label, val) in enumerate(labels):
        if not val:
            continue
        # Label col
        c0 = meta_table.cell(i, 0)
        p0 = c0.paragraphs[0]
        run_l = p0.add_run(label)
        run_l.font.name = 'Segoe UI'
        run_l.font.size = Pt(10)
        run_l.font.bold = True
        run_l.font.color.rgb = RGBColor(113, 113, 122) # Grey
        
        # Value col
        c1 = meta_table.cell(i, 1)
        p1 = c1.paragraphs[0]
        run_v = p1.add_run(val)
        run_v.font.name = 'Segoe UI'
        run_v.font.size = Pt(10)
        run_v.font.color.rgb = RGBColor(39, 39, 42)

    doc.add_page_break()

def add_toc(doc, config):
    """Injects a standard Word TOC field so Word can dynamically generate the directory index."""
    language = config.get("language", "en")
    toc_title = "Mục Lục" if language == "vi" else "Table of Contents"
    
    title_p = doc.add_paragraph()
    title_run = title_p.add_run(toc_title)
    title_run.font.name = 'Segoe UI'
    title_run.font.size = Pt(16)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(30, 58, 138)
    title_p.paragraph_format.space_after = Pt(12)

    toc_p = doc.add_paragraph()
    toc_p.paragraph_format.space_after = Pt(24)
    run = toc_p.add_run()
    
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

    # Insert page break after TOC
    doc.add_page_break()

# ==========================================
# CORE MARKDOWN TO DOCX BUILDER PIPELINE
# ==========================================

def parse_markdown_to_docx(doc, md_text, is_first_file=False, language="en"):
    """Reads Markdown content line-by-line and translates blocks into Word structures."""
    lines = md_text.split('\n')
    
    in_code_block = False
    code_content = []
    
    in_table = False
    table_rows = []
    
    is_first_h1 = True
    
    # Process line-by-line
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        stripped = line.strip()

        # A. Blockquote Parser (> text)
        if stripped.startswith('>'):
            quote_lines = []
            while idx < len(lines) and lines[idx].strip().startswith('>'):
                # Strip the '>' and leading space
                quote_line = lines[idx].strip()[1:].strip()
                quote_lines.append(quote_line)
                idx += 1
            # Write the combined blockquote
            write_blockquote(doc, ' '.join(quote_lines))
            continue

        # B. Horizontal Rule Parser (---)
        if stripped == '---':
            write_horizontal_rule(doc)
            idx += 1
            continue

        # C. Code Block Parser (```)
        if stripped.startswith('```'):
            if in_code_block:
                # End of code block - write single cell highlighted table
                in_code_block = False
                write_code_block(doc, '\n'.join(code_content))
                code_content = []
            else:
                in_code_block = True
            idx += 1
            continue

        if in_code_block:
            code_content.append(line)
            idx += 1
            continue

        # D. Table Block Parser (| ... |)
        if stripped.startswith('|'):
            in_table = True
            table_rows.append(stripped)
            idx += 1
            continue
        elif in_table:
            # End of table block - process rows
            in_table = False
            write_styled_table(doc, table_rows)
            table_rows = []
            # do not skip current line, fall through to normal parsing

        # E. Headings Parser
        if stripped.startswith('#'):
            h_match = re.match(r'^(#{1,6})\s+(.*)', stripped)
            if h_match:
                level = len(h_match.group(1))
                h_text = h_match.group(2)
                
                # We enforce page breaks before Heading 1 to clean up document flows,
                # but skip it for the very first Heading 1 in the document body.
                if level == 1:
                    if not (is_first_file and is_first_h1):
                        doc.add_page_break()
                    is_first_h1 = False
                    
                heading = doc.add_heading(level=level)
                heading_run = heading.add_run(h_text)
                heading_run.font.name = 'Segoe UI'
                heading_run.font.bold = True
                
                # Custom color coding
                if level == 1:
                    heading_run.font.size = Pt(20)
                    heading_run.font.color.rgb = RGBColor(30, 58, 138) # Navy
                    heading.paragraph_format.space_before = Pt(12)
                    heading.paragraph_format.space_after = Pt(8)
                elif level == 2:
                    heading_run.font.size = Pt(14)
                    heading_run.font.color.rgb = RGBColor(37, 99, 235) # Blue
                    heading.paragraph_format.space_before = Pt(12)
                    heading.paragraph_format.space_after = Pt(6)
                else:
                    heading_run.font.size = Pt(12)
                    heading_run.font.color.rgb = RGBColor(75, 85, 99)  # Grey-Blue
                    heading.paragraph_format.space_before = Pt(8)
                    heading.paragraph_format.space_after = Pt(4)
            idx += 1
            continue

        # F. Bullet List Parser (- or * list, supports indents)
        bullet_match = re.match(r'^(\s*)([-*])\s+(.*)', line)
        if bullet_match:
            indent_spaces = len(bullet_match.group(1))
            list_text = bullet_match.group(3)
            
            # Determine nesting level based on indentation (standard is 4 spaces per indent)
            if indent_spaces >= 8:
                style_name = 'List Bullet 3'
            elif indent_spaces >= 4:
                style_name = 'List Bullet 2'
            else:
                style_name = 'List Bullet'
                
            p = doc.add_paragraph(style=style_name)
            p.paragraph_format.space_after = Pt(3)
            add_inline_formatting(p, list_text)
            idx += 1
            continue

        # G. Numbered List Parser (1. or 2., supports indents)
        num_match = re.match(r'^(\s*)(\d+)\.\s+(.*)', line)
        if num_match:
            indent_spaces = len(num_match.group(1))
            list_text = num_match.group(3)
            
            # Determine nesting level based on indentation
            if indent_spaces >= 8:
                style_name = 'List Number 3'
            elif indent_spaces >= 4:
                style_name = 'List Number 2'
            else:
                style_name = 'List Number'
                
            p = doc.add_paragraph(style=style_name)
            p.paragraph_format.space_after = Pt(3)
            add_inline_formatting(p, list_text)
            idx += 1
            continue

        # H. Image Embeddings Parser ![alt](url)
        if stripped.startswith('![') and '](' in stripped:
            img_match = re.search(r'!\[(.*?)\]\((.*?)\)', stripped)
            if img_match:
                img_path = img_match.group(2)
                # Check if file exists before trying to add it
                if os.path.exists(img_path):
                    try:
                        p = doc.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        p.paragraph_format.space_before = Pt(12)
                        p.paragraph_format.space_after = Pt(4)
                        p.add_run().add_picture(img_path, width=Inches(5))
                        
                        # Add Caption
                        cap = doc.add_paragraph()
                        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        fig_prefix = "Hình" if language == "vi" else "Figure"
                        cap_run = cap.add_run(f"{fig_prefix}: {img_match.group(1)}")
                        cap_run.font.name = 'Segoe UI'
                        cap_run.font.size = Pt(9)
                        cap_run.font.italic = True
                        cap_run.font.color.rgb = RGBColor(113, 113, 122)
                        cap.paragraph_format.space_after = Pt(12)
                    except Exception as img_err:
                        # Fallback to text link if picture import fails
                        p = doc.add_paragraph()
                        p.add_run(f"[Image placeholder: {img_match.group(1)} - {img_path}]").italic = True
                else:
                    p = doc.add_paragraph()
                    p.add_run(f"[Image Missing: {img_path}]").italic = True
            idx += 1
            continue

        # I. Standard Paragraph text
        if stripped:
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(6)
            add_inline_formatting(p, stripped)
            
        idx += 1

    # Cleanup dangling tables in loop
    if in_table and table_rows:
        write_styled_table(doc, table_rows)



def write_code_block(doc, code_str):
    """Draws a code block as a single-cell shaded table styled like a GitHub snippet."""
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    
    # Grey background
    set_cell_background(cell, "F1F5F9")
    # Set cell margins (dxa values: 160 dxa = 8pt)
    set_cell_margins(cell, top=160, bottom=160, left=200, right=200)
    # Slate grey left border, remove others
    set_cell_borders(cell, top=None, bottom=None, left="94A3B8", right=None)

    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(0)
    
    run = p.add_run(code_str)
    run.font.name = 'Consolas'
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(15, 23, 42) # dark slate text


def write_styled_table(doc, rows_list):
    """Parses markdown table grid and renders a highly styled native Word table."""
    # Remove separator row (like |:---|:---|)
    cleaned_rows = []
    for r in rows_list:
        if re.search(r'^[|\s:-]+$', r):
            continue
        cleaned_rows.append(r)

    if not cleaned_rows:
        return

    # Parse columns count
    header_cols = [c.strip() for c in cleaned_rows[0].split('|')[1:-1]]
    num_cols = len(header_cols)
    num_rows = len(cleaned_rows)

    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.autofit = True

    # Iterate rows and cells
    for r_idx, raw_row in enumerate(cleaned_rows):
        cells_data = [c.strip() for c in raw_row.split('|')[1:-1]]
        
        # Pad columns if formatting matches unevenly
        while len(cells_data) < num_cols:
            cells_data.append("")

        for c_idx in range(num_cols):
            cell = table.cell(r_idx, c_idx)
            set_cell_margins(cell, top=120, bottom=120, left=160, right=160)
            
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1

            # Render text
            cell_text = cells_data[c_idx]
            
            if r_idx == 0:
                # Header row styling: Navy background, White bold text
                set_cell_background(cell, "1E3A8A")
                set_cell_borders(cell, top="1E3A8A", bottom="1E3A8A", left=None, right=None)
                
                run = p.add_run()
                run.bold = True
                run.font.name = 'Segoe UI'
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(255, 255, 255) # white text
                add_inline_formatting(p, cell_text)
            else:
                # Data rows styling
                # Striped background colors
                bg_color = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
                set_cell_background(cell, bg_color)
                # Thin grey bottom border
                set_cell_borders(cell, top=None, bottom="E2E8F0", left=None, right=None)
                
                run = p.add_run()
                run.font.name = 'Segoe UI'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(39, 39, 42)
                add_inline_formatting(p, cell_text)


def translate_markdown(content):
    if GoogleTranslator is None:
        print("[Builder] GoogleTranslator is not imported. Skipping translation.")
        return content

    # Normalize carriage returns for Windows compatibility
    content = content.replace("\r\n", "\n").replace("\r", "\n")

    print("[Builder] Starting optimized translation of Markdown content...")
    try:
        translator = GoogleTranslator(source='en', target='vi')
        
        # 1. Extract code blocks to preserve them untranslated
        code_pattern = r'(```.*?```)'
        code_blocks = re.findall(code_pattern, content, re.DOTALL)
        
        placeholder_text = content
        placeholders = []
        for idx, block in enumerate(code_blocks):
            placeholder = f"__CODE_BLOCK_PLACEHOLDER_{idx}__"
            placeholders.append((placeholder, block))
            placeholder_text = placeholder_text.replace(block, f"\n\n{placeholder}\n\n")
            
        # 2. Split into chunks of up to 4000 characters along double newlines
        paragraphs = placeholder_text.split("\n\n")
        chunks = []
        current_chunk = []
        current_length = 0
        
        for para in paragraphs:
            if current_length + len(para) + 2 > 4000:
                if current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                current_chunk = [para]
                current_length = len(para)
            else:
                current_chunk.append(para)
                current_length += len(para) + 2
                
        if current_chunk:
            chunks.append("\n\n".join(current_chunk))
            
        # 3. Translate each chunk
        translated_chunks = []
        for i, chunk in enumerate(chunks):
            chunk_strip = chunk.strip()
            if re.match(r'^__CODE_BLOCK_PLACEHOLDER_\d+__$', chunk_strip):
                translated_chunks.append(chunk)
                continue
                
            try:
                translated_chunk = translator.translate(chunk)
            except Exception as e:
                print(f"      [Builder] Error translating chunk {i+1}, retrying: {e}")
                import time
                time.sleep(1)
                try:
                    translated_chunk = translator.translate(chunk)
                except:
                    translated_chunk = chunk
            
            translated_chunks.append(translated_chunk)
            import time
            time.sleep(0.3) # sleep to prevent rate limit
            
        translated_content = "\n\n".join(translated_chunks)
        
        # 4. Restore the original code blocks
        for placeholder, original_block in placeholders:
            translated_content = translated_content.replace(placeholder, original_block)
            idx_str = str(placeholders.index((placeholder, original_block)))
            translated_content = re.sub(
                r'__\s*CODE\s*BLOCK\s*PLACEHOLDER\s*_\s*' + idx_str + r'\s*__',
                original_block,
                translated_content,
                flags=re.IGNORECASE
            )
            
        return translated_content
    except Exception as err:
        print(f"[Builder] Translation engine failure: {err}")
        return content


def build_document(config, output_stream=None):
    """Executes the programmatic builder compiling all markdown sections into a styled Word document."""
    try:
        output_file = config.get("output", "srs_document.docx")
        files = config.get("files", [])
        markdown_content = config.get("markdown", "")
        language = config.get("language", "en")
        
        # Merge files into markdown_content if files are defined but markdown_content is empty
        if not markdown_content and files:
            print("[Builder] Concatenating files in memory...")
            content_list = []
            for f_path in files:
                if not os.path.exists(f_path):
                    print(f"[Error] File not found: {f_path}")
                    return False
                with open(f_path, "r", encoding="utf-8") as f:
                    content_list.append(f.read())
            markdown_content = "\n\n".join(content_list)

        # Translate markdown content if language is vi
        if language == "vi" and markdown_content:
            markdown_content = translate_markdown(markdown_content)

        doc = docx.Document()
        
        # Override default styles
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Segoe UI'
        font.size = Pt(11)
        font.color.rgb = RGBColor(39, 39, 42) # near-black charcoal

        # Setup standard 1-inch margins
        for section in doc.sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        # 1. Build Cover Page
        build_cover_page(doc, config)

        # 2. Add Table of Contents
        add_toc(doc, config)

        # 3. Compile Markdown
        if markdown_content:
            parse_markdown_to_docx(doc, markdown_content, is_first_file=True, language=language)
        else:
            print("[Error] No files or markdown content provided.")
            return False

        # Save document either to file-like stream (BytesIO) or to disk
        if output_stream is not None:
            doc.save(output_stream)
        else:
            doc.save(output_file)
        return True
    except Exception as e:
        print(f"[Error] Programmatic builder failed: {e}")
        import traceback
        traceback.print_exc()
        return False
