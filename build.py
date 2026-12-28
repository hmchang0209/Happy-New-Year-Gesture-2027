"""Build the recipient's static site locally. No network access or publishing."""
from pathlib import Path
import argparse, base64, re, json, html, shutil, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parent
def stop(msg):
    raise SystemExit(msg)
def string(v,n,key):
    if not isinstance(v,str) or not v.strip() or len(v.strip())>n or any(ord(ch)<32 for ch in v.strip()):
        stop(f'请检查{key}，应为 1 到 {n} 字的单行文本。')
    return v.strip()
def letter(source):
    if not isinstance(source,str):stop('请填写祝福正文')
    lines=[]
    for row in source.splitlines():
        row=row.strip()
        while row:
            n=min(13,len(row))
            if len(row)>13:
                marks=[i+1 for i,ch in enumerate(row[:13]) if i>=4 and ch in '，。？！、：；,.!? ']
                if marks:n=marks[-1]
                elif len(row)<19:n=(len(row)+1)//2
                while n>1 and row[n] in '，。！？、；：.,!?）”':n-=1
            lines.append(row[:n].strip())
            row=row[n:].strip()
    if not 1<=len(lines)<=4:stop('祝福排版后需 1–4 行，每行最多 13 字，请精简后重试。')
    return '\n'.join(lines)
def img(file):
    if file.is_symlink() or file.stat().st_size>35_000_000: stop('请用不超过 35 MB 的普通照片文件。')
    def data(mime,b):return 'data:image/'+mime+';base64,'+base64.b64encode(b).decode('ascii')
    if file.suffix.lower()=='.webp':
        raw=file.read_bytes()
        if raw[:4]==b'RIFF' and raw[8:16] in (b'WEBPVP8 ', b'WEBPVP8L') and int.from_bytes(raw[16:20],'little')+20 in (len(raw),len(raw)-1) and len(raw)<220000:
            return data('webp',raw)
    # Decode, auto-orient and re-encode in memory or a temporary directory.
    try:
        from PIL import Image, ImageOps
    except ImportError:
        Image=None
    if Image:
        from io import BytesIO
        try:
            with Image.open(file) as source:
                if source.width*source.height>65000000:stop('请缩小这张照片：'+file.name)
                im=ImageOps.exif_transpose(source).convert('RGB')
                im.thumbnail((960,960),Image.Resampling.LANCZOS)
                clean=Image.new('RGB',im.size);clean.paste(im)
                buf=BytesIO();clean.save(buf,'JPEG',quality=86,optimize=True)
                return data('jpeg',buf.getvalue())
        except OSError:pass
    if sys.platform=='darwin' and shutil.which('sips'):
        with tempfile.TemporaryDirectory() as td:
            pic=Path(td)/'scaled.jpg'
            info=subprocess.run(['sips','-g','pixelWidth','-g','pixelHeight',str(file)],capture_output=True,text=True)
            sizes=re.findall(r'pixel(?:Width|Height): (\d+)',info.stdout)
            resize=['-Z','960'] if not sizes or max(map(int,sizes))>960 else []
            r=subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','82',*resize,str(file),'--out',str(pic)],capture_output=True)
            if r.returncode==0 and pic.exists():return data('jpeg',strip_jpeg(pic.read_bytes()))
    if shutil.which('ffmpeg'):
        r=subprocess.run(['ffmpeg','-v','error','-i',str(file),'-frames:v','1','-map_metadata','-1','-vf',"scale='min(960,iw)':'min(960,ih)':force_original_aspect_ratio=decrease",'-q:v','4','-c:v','mjpeg','-f','image2pipe','-'],capture_output=True)
        if r.returncode==0 and r.stdout:return data('jpeg',strip_jpeg(r.stdout))
    b=file.read_bytes()
    if b[:2]==b'\xff\xd8' and len(b)<1500000:return data('jpeg',strip_jpeg(b))
    stop('这台电脑无法转换 '+file.name+'。请使用已摆正的 1.5 MB 以内 JPG，或在有 Pillow、sips 或 ffmpeg 的环境生成。')
def strip_jpeg(b):
    if not b.startswith(b'\xff\xd8'):stop('照片编码失败')
    out=bytearray(b[:2]);i=2
    while i+4<=len(b):
        if b[i]!=255:break
        marker=b[i+1]
        if marker==218:return bytes(out)+b[i:]
        size=int.from_bytes(b[i+2:i+4],'big')
        if size<2 or i+size+2>len(b):break
        if not (225<=marker<=239 or marker==254):out.extend(b[i:i+size+2])
        i+=size+2
    stop('JPG 格式异常，请重新导出')
def build():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo',action='store_true',help='用内置文字卡预览，不读取照片')
    args=parser.parse_args()
    cfg=json.loads((ROOT/'card.json').read_text(encoding='utf-8-sig'))
    to=string(cfg.get('to'),8,'收件人')
    sender=string(cfg.get('from'),8,'署名')
    wish=letter(cfg.get('letter'))
    if args.demo:
        pics=['data:image/svg+xml;base64,'+base64.b64encode(('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800"><rect width="800" height="800" fill="'+color+'"/><text font-size="100" text-anchor="middle" x="400" y="430" fill="#ffebc2">'+title+'</text></svg>').encode()).decode() for color,title in [('#103750','跨年快乐'),('#773b44','2027')]]
        caps=['第一张回忆','第二张回忆']
    else:
        photos=ROOT/'photos'
        if not photos.is_dir() or photos.is_symlink():stop('请先在 photos 里放入本次的 2–8 张照片。')
        files=sorted(f for f in photos.iterdir() if f.is_file() and not f.name.startswith('.') and f.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.heic'))
        if not 2<=len(files)<=8:stop('请只放 2–8 张照片。')
        pics=[img(f) for f in files]
        caps=cfg.get('captions',[])
        if not isinstance(caps,list) or len(caps)>len(pics):stop('配文数量不能多于照片。')
        caps=[string(v,14,'照片配文') for v in caps]+['我们的 2026']*(len(pics)-len(caps))
    obj=dict(to=to,letter=wish,pictures=pics,captions=caps,paper='post',face='xing',align='left',bold=False,date='2026 年 12 月 31 日',**{'from':sender})
    text=(ROOT/'template.html').read_text(encoding='utf-8')
    assert text.count('__CARD_DATA__')==1 and text.count('__TO__')==2
    text=text.replace('__TO__',html.escape(to)).replace('__CARD_DATA__',json.dumps(obj,ensure_ascii=True).replace('<','\\u003c'))
    # Compact entry page. Images are bundled with the renderer to avoid tainted WebGL textures.
    chunks=list(re.finditer('<script>(.*?)</script>',text,re.S))
    if len(chunks)!=6:stop('请检查模板版本。')
    music=[p for p in [ROOT/'music.m4a',ROOT/'music.mp3'] if p.is_file() and not args.demo]
    if len(music)>1:stop('只需保留一个配乐文件。')
    code='\n;\n'.join(m.group(1) for m in chunks[1:])
    if music:
        f=music[0]
        if f.is_symlink() or not 0<f.stat().st_size<6000000:stop('请提供不超过 6 MB 的授权配乐片段。')
        audio=f.read_bytes()
        if not (audio[4:8]==b'ftyp' or audio[:3]==b'ID3' or (audio[:1]==b'\xff' and len(audio)>1 and audio[1]>=224)):stop('配乐应为 M4A 或 MP3。')
        score=(ROOT/'sound.js').read_text().replace('__SOUND_DATA__',base64.b64encode(audio).decode())
        code=code.replace('// No song is distributed with this template.',score)
    text=text[:chunks[1].start()]+'<script src="card.js"></script></body></html>'
    text=text.replace('</style>', 'main{background:#040918 url(data:image/webp;base64,'+base64.b64encode((ROOT/'poster.webp').read_bytes()).decode()+') center/cover no-repeat}</style>')
    print('配乐已加入' if music else '仅保留互动音效')
    dest=ROOT/('preview' if args.demo else 'dist')
    if dest.is_symlink() or (dest.exists() and any(f.name not in {'index.html','hand.bin','core.bin','card.js'} or f.is_symlink() for f in dest.iterdir())):stop('输出目录含其他文件，请另用空白工程。')
    dest.mkdir(exist_ok=True)
    for n in ('core.bin','hand.bin'):shutil.copyfile(ROOT/n,dest/n)
    (dest/'card.js').write_text(code,encoding='utf-8')
    (dest/'index.html').write_text(text,encoding='utf-8')
    print(f'{dest.name}/index.html 已生成，收件人 {to}，署名 {sender}，{len(pics)} 张照片，{len(wish.splitlines())} 行祝福。')
    print('本地示例，不要发布。' if args.demo else '仅选 dist 文件夹中的四个文件发布，持链接者可查看和转发。')
if __name__=='__main__':build()
