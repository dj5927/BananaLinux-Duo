"""Change only the pixel loop of the reviewed portrait renderer."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])
if hashlib.sha256(p.read_bytes()).hexdigest()!='3450a73dc1a7b8d8804439a72f4f3a21869c9a450f45a951d7f3da79b85bd634':
    raise ValueError('unexpected renderer')
s=p.read_text()
i=s.index(' for(unsigned py=0;py<out->h;++py){')
j=s.index(' return true;',i)
p.write_text(s[:i]+''' /* Cache one scanline in local RAM. Adjacent destination rows often
    sample the same source coordinate. Never read a scanout buffer. */
 uint32_t line[1280];
 int previous=-2;
 for(unsigned py=0;py<out->h;++py){
   if(row[py]!=previous){
     previous=row[py];
     if(previous<0){
       for(unsigned px=0;px<out->w;++px) line[px]=0xff000000u;
     } else {
       const size_t step=top?src->stride:src->bpp;
       const uint8_t *base=src->pixels+(size_t)previous*(top?src->bpp:src->stride);
       int last=-1;
       uint32_t color=0xff000000u;
       for(unsigned px=0;px<out->w;++px){
         if(col[px]!=last){
           last=col[px];
           color=last<0?0xff000000u:duo_fbneo_color(base+(size_t)last*step,src->bpp);
         }
         line[px]=color;
       }
     }
   }
   memcpy(out->pixels+(size_t)py*out->stride,line,(size_t)out->w*4);
 }
'''+s[j:])
