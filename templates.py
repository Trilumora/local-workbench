"""Make editable Office files in memory so a failed export never replaces a file."""
from datetime import date
from io import BytesIO


def _minutes(title):
    from docx import Document
    from docx.shared import Pt, RGBColor
    d = Document()
    d.add_heading(title, 0)
    info = d.add_paragraph(f'{date.today():%Y 年 %m 月 %d 日}     |     参会人：')
    info.runs[0].font.color.rgb = RGBColor.from_string('586981')
    for section in ['会议目标', '讨论与结论', '行动清单']:
        d.add_heading(section, 1)
        if section != '行动清单':
            d.add_paragraph().paragraph_format.space_after = Pt(24)
    table = d.add_table(rows=5, cols=4, style='Light Shading Accent 1')
    for cell, text in zip(table.rows[0].cells, ['事项', '负责人', '截止时间', '状态']):
        cell.text = text
    return d


def _tracker(title):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    book = Workbook()
    sheet = book.active
    sheet.title = '工作台账'
    book.properties.title = title
    sheet.append(['编号', '任务事项', '负责人', '开始日期', '截止日期', '状态', '备注'])
    sheet.freeze_panes = 'A2'
    sheet.auto_filter.ref = 'A1:G201'
    sheet.row_dimensions[1].height = 30
    for c, width in zip(sheet[1], (14, 34, 15, 18, 18, 15, 32)):
        c.font = Font(name='微软雅黑', bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='385AC5')
        c.alignment = Alignment(horizontal='center', vertical='center')
        sheet.column_dimensions[c.column_letter].width = width
    for r in range(2, 202):
        sheet.cell(r, 1).number_format = '@'
        for c in (4, 5):
            sheet.cell(r, c).number_format = 'yyyy-mm-dd'
    status = DataValidation(type='list', formula1='"未开始,进行中,已完成,待确认"', allow_blank=True)
    sheet.add_data_validation(status)
    status.add('F2:F201')
    return book


def _report(title):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    for i, text in enumerate([title, '工作进展', '问题与对策', '下一步计划']):
        slide = deck.slides.add_slide(deck.slide_layouts[1 if i else 0])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string('F2F6FF' if i else '203586')
        accent=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.9), Inches(.65 if i else 1.7), Inches(.78), Inches(.075))
        accent.fill.solid()
        accent.fill.fore_color.rgb = RGBColor.from_string('3C6AFF' if i else '7FDBD3')
        accent.line.fill.background()
        accent.shadow.inherit = False
        head = slide.shapes.title
        head.left, head.width, head.top = Inches(.8), Inches(11.7), Inches(.85 if i else 2)
        head.height=Inches(.8 if i else 2.1)
        head.text = text
        head.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        head.text_frame.word_wrap=True
        head.text_frame.paragraphs[0].alignment=PP_ALIGN.LEFT
        font = head.text_frame.paragraphs[0].font
        size = 32 if i else 19 if len(title)>43 else 26 if len(title)>28 else 34 if len(title)>16 else 44
        font.name, font.bold, font.size = '微软雅黑', True, Pt(size)
        font.color.rgb = RGBColor.from_string('203586' if i else 'FFFFFF')
        body = slide.placeholders[1]
        body.left, body.width = Inches(.8), Inches(11.7)
        body.top, body.height = (Inches(1.95), Inches(4.9)) if i else (Inches(4.32), Inches(.65))
        if not i:
            body.text = date.today().strftime('%Y.%m.%d')
            body.text_frame.paragraphs[0].alignment=PP_ALIGN.LEFT
            body.text_frame.paragraphs[0].font.size=Pt(19)
            body.text_frame.paragraphs[0].font.color.rgb = RGBColor.from_string('B9D7FF')
        else:
            number=slide.shapes.add_textbox(Inches(11.4),Inches(.85),Inches(1),Inches(.5))
            number.text=f'{i:02d}'
            fmt=number.text_frame.paragraphs[0]
            fmt.alignment=PP_ALIGN.RIGHT
            fmt.font.size=Pt(18)
            fmt.font.color.rgb=RGBColor.from_string('5673BB')
    return deck


def generate(kind, title):
    doc = {'docx': _minutes, 'xlsx': _tracker, 'pptx': _report}[kind](title)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
