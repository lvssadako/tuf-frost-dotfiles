#include <cairo/cairo.h>
#include <cmath>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <random>
using namespace std;
using C=unsigned;
constexpr double pi=M_PI,tau=2*pi;
const int W=1920,H=1200,N=240;
cairo_t* c;
mt19937 rng;
double rnd(){return rng()/4294967296.;}
struct Palette{C zenith,cloud,dawn,sun,far,mid,ink,lit;};
Palette palettes[]={
 {0x201934,0x754465,0xf59b99,0xffefd5,0x764563,0x432c50,0x1d1931,0xffaa9f},
 {0x0c2a46,0x408492,0xc4e6ce,0xfff6c8,0x598e93,0x224961,0x0e253a,0xa7eddb},
 {0x332941,0xb65240,0xffbf72,0xffedb1,0x9a5150,0x562f3b,0x221b2b,0xffae6a},
 {0x151937,0x495e97,0xd0cbea,0xf6f5ff,0x737ca6,0x343c65,0x161b38,0xc4d3ff}};
Palette p;
void col(C k,double a=1){cairo_set_source_rgba(c,((k>>16)&255)/255.,((k>>8)&255)/255.,(k&255)/255.,a);}
void stop(cairo_pattern_t*g,double v,C k,double a=1){cairo_pattern_add_color_stop_rgba(g,v,((k>>16)&255)/255.,((k>>8)&255)/255.,(k&255)/255.,a);}
void grad(int y,int h,C a,C b,C d){auto g=cairo_pattern_create_linear(0,y,0,y+h);stop(g,0,a);stop(g,.64,b);stop(g,1,d);cairo_rectangle(c,0,y,W,h);cairo_set_source(c,g);cairo_fill(c);cairo_pattern_destroy(g);}
void glow(double x,double y,double r,C k,double a){auto g=cairo_pattern_create_radial(x,y,0,x,y,r);stop(g,0,k,a);stop(g,.5,k,a*.28);stop(g,1,k,0);cairo_set_source(c,g);cairo_rectangle(c,x-r,y-r,2*r,2*r);cairo_fill(c);cairo_pattern_destroy(g);}
void rect(double x,double y,double w,double h,C k,double a=1){col(k,a);cairo_rectangle(c,x,y,w,h);cairo_fill(c);}
void circ(double x,double y,double r,C k,double a=1){col(k,a);cairo_arc(c,x,y,r,0,tau);cairo_fill(c);}
void line(double x,double y,double X,double Y,double w,C k,double a=1){col(k,a);cairo_set_line_width(c,w);cairo_move_to(c,x,y);cairo_line_to(c,X,Y);cairo_stroke(c);}
void hill(double base,double seed,double amp,C k){col(k);cairo_move_to(c,0,H);for(int x=0;x<=W;x+=2){double y=0;for(double f=1;f<130;f*=2.07)y+=sin(x*f*.004+seed*f)/pow(f,.86);cairo_line_to(c,x,base+y*amp+rnd()*4);}cairo_line_to(c,W,H);cairo_fill(c);}
void town(int y,C k,double scale){
 for(double x=-20;x<W;){double w=(20+40*rnd())*scale,h=(20+80*rnd())*scale;
 rect(x,y-h,w,h+4,k);rect(x+w*.3,y-h-6,w*.42,8,k);if(rnd()>.6)rect(x+w*.6,y-h-22,1,26,k);
 for(double i=4;i<w-6;i+=8*scale)for(double j=9;j<h-3;j+=11*scale)
 if(rnd()>.6)rect(x+i,y-j,4*scale,3*scale,rnd()>.6?p.sun:p.lit,.35+.6*rnd());
 x+=w-1;}
}
void arch(int x,int y){
 cairo_save(c);cairo_translate(c,x,y);C r=0x9e3b32;
 for(int i:{-1,1}){line(i*75,-189,i*88,2,17,r);line(i*78,-189,i*91,2,7,p.ink,.6);line(i*87,-36,i*89,1,20,p.ink);}
 rect(-119,-141,238,10,r);rect(-112,-177,224,13,r);rect(-8,-170,16,36,r);rect(-10,-164,20,29,p.ink);
 for(int i=-131;i<132;i++){double yy=-190-.00095*i*i;rect(i,yy,1,12,p.ink);rect(i,yy+12,1,6,r);}
 for(int i=-68;i<69;i++){double yy=-131+.002*(4624-i*i);rect(i,yy,1,2,p.ink);if(i%23==0)rect(i,yy,3,11,p.sun,.75);}
 cairo_restore(c);
}
int main(int argc,char**argv){
 int mode=atoi(argv[1]),kind=atoi(argv[2]);p=palettes[mode];rng.seed(116+mode*7+kind);
 auto surface=cairo_image_surface_create(CAIRO_FORMAT_RGB24,W,H);c=cairo_create(surface);
 int sx=(kind==0?1310:kind==1?582:1445)-mode*58,sy=(kind==2?312:465)+mode*28;
 grad(0,816,p.zenith,p.cloud,p.dawn);glow(sx,sy,490,p.sun,.43);glow(sx,sy,173,p.sun,.36);circ(sx,sy,kind==2?82:58,p.sun);
 for(int i=0;i<1250;i++){double x=W*rnd(),y=4+680*rnd();if(hypot(x-sx,y-sy)<100)continue;circ(x,y,.45+rnd(),p.sun,.7*rnd()*max(0.,1-y/680));}
 for(int i=0;i<33;i++){double x=W*rnd(),y=190+540*rnd(),l=118+350*rnd();for(int j=0;j<25;j++){double z=rnd();rect(x+z*l,y+sin(z*8)*5+rnd()*8,9+(.2+z)*90*rnd(),.8+rnd()*4,p.sun,.035+rnd()*.062);}}
 hill(694,mode+kind*7+8,52,p.far);hill(754,mode*5+kind*9+13,33,p.mid);
 if(kind==1){town(810,p.mid,1.46);rect(0,810,W,400,p.ink);town(895,p.ink,1.19);}
 else {town(806,p.mid,.51);grad(806,394,p.far,p.mid,p.ink);glow(sx,849,201,p.lit,.32);
 if(!kind)arch(658+mode*82,916);
 else{int x=485+mode*46;hill(1044,mode+2,44,p.ink);rect(x-22,692,44,205,p.ink);rect(x-33,695,66,7,p.ink);rect(x-18,658,36,36,p.mid);rect(x-14,666,28,15,p.sun);rect(x-21,654,42,6,p.ink);rect(x-1,630,2,28,p.ink);glow(x,674,65,p.sun,.72);for(int j=0;j<360;j++)circ(x+100*(rnd()-.5)*4,937+80*rnd(),10+40*rnd(),p.ink);}
 }
 if(kind==1){
 for(int i:{0,1}){int x=i==0?210:1715,y=i==0?195:390;rect(x,y,14,1040,p.ink);for(int j=0;j<3;j++){rect(x-56,y+25+j*60,130,6,p.ink);for(int a:{-45,-12,34,66})rect(x+a,y+13+j*60,7,14,p.ink);}}
 for(int j=0;j<9;j++){int yy=215+(j/3)*60;double sag=94+rnd()*170;col(p.ink,.85);cairo_set_line_width(c,1+rnd()*2);cairo_move_to(c,-30,yy-100);cairo_line_to(c,174+j%3*48,yy);cairo_curve_to(c,575,yy+sag,1280,yy+sag+205,1680+j%3*48,yy+195);cairo_line_to(c,W,yy+146);cairo_stroke(c);}
 rect(0,966,W,38,p.ink);for(int i=0;i<W;i+=205){rect(i,960,30,244,p.ink);line(i,1114,i+200,1000,12,p.ink);}
 }
 if(kind!=1)for(int i=0;i<130;i++){double x=rnd()*W,y=838+rnd()*248;rect(x,y,20+75*rnd(),1.4,p.sun,.16*rnd());}
 auto frame=cairo_image_surface_create(CAIRO_FORMAT_RGB24,W,H);
 cairo_destroy(c);c=cairo_create(frame);
 for(int f=0;f<N;f++){
 double t=double(f)/N,u=t*tau;
 cairo_set_source_surface(c,surface,0,0);cairo_paint(c);
 rng.seed(404+kind+mode*35);
 if(kind!=1){
 for(int j=0;j<1850;j++){double v=rnd(),x=rnd()*W,y=807+v*390;double a=.5+.5*sin(u*(1+j%3)+x*.1+v*30);double shine=max(0.,1-abs(x-sx)/(48+180*v));rect(x+sin(u*2+j)*6,y,(6+v*33)*(.2+a),.8+v,p.sun,(.03+shine*.53)*a);}
 if(!kind)for(int j=0;j<65;j++){double a=sin(j+u*2);rect(658+mode*82-90+rnd()*180+a*7,918+j*2,2+20*rnd(),1.7,0x8c2931,.23*(1+a));}
 if(kind==2)glow(485+mode*46,674,145,p.sun,.19+.13*sin(u*2));}
 else{
 double x=-1840+t*3900;
 for(int i=0;i<6;i++){double X=x+i*302;rect(X,884,297,82,p.mid);rect(X,878,297,11,p.ink);rect(X,940,297,7,p.lit);rect(X+34,869,110,11,p.ink);
 for(int j=0;j<9;j++){double xx=X+9+j*32;rect(xx,898,24,31,p.sun,.94);line(xx,906,xx+24,906,1,p.mid);if((j+i)%3==0){circ(xx+13,919,5,p.mid);rect(xx+8,924,11,5,p.mid);}}}
 glow(x+1805,934,47,p.sun,.68);
 for(int i=0;i<W;i+=33)rect(i,933,3,45,p.ink);
 rect(0,931,W,4,p.ink);rect(0,968,W,23,p.ink);rect(0,978,W,2,p.mid);
 }
 for(int j=0;j<(kind==1?910:240);j++){
 double z=rnd(),x=fmod(2150*rnd()+2150*t*(kind==0?1:0)+26*sin(u+j)+105,2150)-100,y=fmod(1330*rnd()+1330*t*(kind==1?2:mode==3?1:0)+22*cos(u+j*.13)+80,1330)-54;
 if(kind==1)line(x,y,x-3*z,y+18*z,.45+z,p.sun,.11+.16*z);
 else if(kind==0 && mode!=3){cairo_save(c);cairo_translate(c,x,y);cairo_rotate(c,u*2+j);cairo_scale(c,1.8,.27+.65*abs(sin(u*3+j)));circ(0,0,1+3*z,p.lit,.6*z);cairo_restore(c);}
 else circ(x,y,.8+z*2.2,p.sun,.35+.3*sin(u*2+j));}
 if(f==0)cairo_surface_write_to_png(frame,"preview.png");
 cairo_surface_flush(frame);if(fwrite(cairo_image_surface_get_data(frame),1,W*H*4,stdout)!=W*H*4)return 1;
 }
}
