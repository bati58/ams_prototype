"""Searchable A4 documents. Layout uses millimetres and embedded font subsets."""
from pathlib import Path
import os
import sys

VENDOR=Path(__file__).resolve().parent/'vendor'
sys.path.insert(0,str(VENDOR/'fpdf-1.7.2-py2.py3-none-any.whl'))
try:
    from fpdf import fpdf
finally:
    sys.path.pop(0)
fpdf.FPDF_CACHE_MODE=1  # No pickle cache files next to application or system fonts.
ETHIOPIC=next((p for p in [
    Path(os.getenv('WINDIR','C:/Windows'))/'Fonts'/'nyala.ttf',
    Path('/usr/share/fonts/truetype/noto/NotoSansEthiopic-Regular.ttf'),
    Path('/usr/share/fonts/truetype/abyssinica/AbyssinicaSIL-Regular.ttf')
] if p.is_file()),None)
NAVY=(20,42,73)
BLUE=(30,78,191)
MUTED=(72,95,121)
LIGHT=(232,240,255)
WHITE=(255,255,255)


class Document:
    def __init__(self,data):
        self.data=data
        self.pdf=fpdf.FPDF()
        self.pdf.set_auto_page_break(False)
        for style,name in [('','Regular'),('B','Bold')]:
            self.pdf.add_font('Inter',style,str(VENDOR/f'Inter-{name}.ttf'),uni=True)
        self.eth=False
        self.head=None

    def font(self,char,size,bold):
        if ETHIOPIC and 0x1200<=ord(char)<=0x139f:
            if not self.eth:
                self.pdf.add_font('Eth','',str(ETHIOPIC),uni=True)
                self.eth=True
            self.pdf.set_font('Eth','',size)
        else:
            self.pdf.set_font('Inter','B' if bold else '',size)

    def wrap(self,value,width,size,bold=False):
        text='—' if value is None else str(value)
        lines=[]
        line=''
        length=0
        for char in text:
            self.font(char,size,bold)
            widths=self.pdf.current_font['cw']
            if ord(char)>=len(widths) or not widths[ord(char)]:
                char='[U+%04X]'%ord(char)
                self.font('A',size,bold)
            advance=self.pdf.get_string_width(char)
            if length+advance>width and line:
                split=line.rfind(' ')
                if split>=len(line)//2:
                    lines.append(line[:split])
                    line=line[split+1:]
                    length=sum(self.width(c,size,bold) for c in line)
                else:
                    lines.append(line)
                    line=''
                    length=0
            if line or char!=' ':
                line+=char
                length+=advance
        return lines+[line]

    def width(self,c,size,bold):
        self.font(c,size,bold)
        return self.pdf.get_string_width(c)

    def write(self,x,y,text,size=9,bold=False,color=NAVY):
        self.pdf.set_text_color(*color)
        start=0
        while start<len(text):
            self.font(text[start],size,bold)
            end=start+1
            while end<len(text) and (0x1200<=ord(text[end])<=0x139f)==(0x1200<=ord(text[start])<=0x139f):
                end+=1
            chunk=text[start:end]
            self.pdf.text(x,y,chunk)
            x+=self.pdf.get_string_width(chunk)
            start=end

    def box(self,x,y,width,height,color):
        self.pdf.set_fill_color(*color)
        self.pdf.rect(x,y,width,height,'F')

    def page(self):
        p=self.pdf
        p.add_page()
        self.box(0,0,210,27,NAVY)
        self.box(14,7,23,13,BLUE)
        self.write(18,15.5,'AMS',13,True,WHITE)
        self.write(42,12,'Adama Science and Technology University',10,True,WHITE)
        self.write(42,18,'Academic Management System',9,False,LIGHT)
        self.write(165,15,self.data['date'],9,True,WHITE)
        self.box(14,278,182,.35,LIGHT)
        self.write(14,285,'Unofficial sample    /    Fictional records    /    Generated in Addis Ababa time',8,False,MUTED)
        self.write(177,285,'Page '+str(p.page_no()),8,True,BLUE)
        self.y=33
        if self.data['kind']=='transcript':
            title='Academic transcript'
            subtitle=self.data['student']+'   /   '+self.data['name']+'   /   '+(self.data['programme'] or 'Programme unassigned')
        else:
            title=self.data['kind'].capitalize()+' report'
            subtitle=self.data['scope']+'   /   '+self.data['term']['name']
        self.paragraph(title,17,True)
        self.paragraph(subtitle,10,False,MUTED)
        self.y+=4
        if self.head:
            self.header()

    def paragraph(self,text,size=9,bold=False,color=NAVY):
        step=size*.48+1
        for line in self.wrap(text,181,size,bold):
            if self.y+step>274:
                self.page()
            self.write(14,self.y+step-1,line,size,bold,color)
            self.y+=step

    def header(self):
        self.row(self.head,BLUE,True,WHITE)

    def row(self,values,fill,bold=False,color=NAVY):
        cells=[self.wrap(v,w-4,8,bold) for v,w in zip(values,self.widths)]
        lines=max(map(len,cells))
        if self.y+5*lines+4>274:
            self.page()
        # A long section name or a run of unsupported glyph codes can span pages.
        start=0
        while start<lines:
            count=min(lines-start,int((270-self.y)//5))
            height=5*count+4
            self.box(14,self.y,182,height,fill)
            x=16
            for cell,w in zip(cells,self.widths):
                for i,line in enumerate(cell[start:start+count]):
                    self.write(x,self.y+5.7+5*i,line,8,bold,color)
                x+=w
            self.y+=height
            start+=count
            if start<lines:
                self.page()

    def table(self,widths,labels,records,total=None):
        self.widths=widths
        self.head=labels
        if self.y>246:
            self.page()
        else:
            self.header()
        for i,values in enumerate(records):
            self.row(values,(244,247,252) if i%2==0 else WHITE)
        if total:
            self.row(total,LIGHT,True)
        self.head=None
        self.y+=4

    def transcript(self):
        gpa=self.data['gpa']
        final=gpa['cumulative']
        rule={'all':'All attempts','best':'Best attempt','latest':'Latest attempt'}[self.data['repeats']]
        if not self.data['items']:
            self.paragraph('No results have been released.')
            return
        self.paragraph(f"Cumulative GPA  {final['gpa']:.2f}    /    {final['credits']} credits    /    {rule}",11,True,BLUE)
        self.paragraph('Only released results appear. An asterisk marks an attempt excluded from cumulative GPA.',8,False,MUTED)
        for term in gpa['semesters']:
            if self.y>229:
                self.page()
            self.y+=4
            self.paragraph(term['name'],11,True)
            self.paragraph(f"Term GPA  {term['gpa']:.2f}    /    {term['credits']} credits    /    {term['quality']} quality points",9,False,MUTED)
            self.y+=3
            records=[[r['code']+('' if r['included'] else ' *'),r['title'],r['section'],r['credits'],
                      r['mark'],r['grade'],r['points']] for r in self.data['items'] if r['termId']==term['id']]
            self.table([25,65,24,17,15,18,18],['Course','Title','Section','Credits','Mark','Grade','Points'],records)

    def report(self):
        enrolment=self.data['kind']=='enrolment'
        self.paragraph('Reserved seats are pending departmental approval. Enrolled counts active registrations.' if enrolment else
                       'A pass earns grade points. Mean mark and pass rate include all releases, including failures.',9,False,MUTED)
        self.y+=4
        cols=self.data['columns']
        widths=[86,24,24,24,24] if enrolment else [49,19,19,23,17,16,19,20]
        labels=['Course / section']+[label for k,label in cols]
        records=[[r['department']+' · '+r['code']+' / '+r['section']+' · '+r['title']]+[r[k] for k,label in cols]
                 for r in self.data['items']]
        self.table(widths,labels,records,['Total']+[self.data['totals'][k] for k,label in cols])


def render(data):
    doc=Document(data)
    doc.page()
    if data['kind']=='transcript':
        doc.transcript()
    else:
        doc.report()
    return doc.pdf.output(dest='S').encode('latin-1')
