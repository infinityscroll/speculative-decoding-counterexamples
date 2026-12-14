// Enumerate the branches of the very same C++ kernel. Only for tiny test cases.
#include "clustered.cpp"
namespace {
struct Split {double p;};
struct Trace {
    uint64_t path;
    int left;
    bool operator()(double x){
        if(!std::isfinite(x) || x < -1.e-9 || x>1.+1.e-9)throw __LINE__;
        if(x>=1.)return true;
        if(x<=0.)return false;
        if(left--==0)throw Split{x};
        bool ans=path&1;path>>=1;
        return ans;
    }
};
void visit(Plan &z,const int *d,uint64_t path,int len,double w,double *out,int &counter){
    Trace u{path,len};
    if(len>60)throw __LINE__;
    try{
        int tok=z.draw(d,u);
        ++counter;
        if(tok>=0)out[tok]+=w;
        else{
            for(int i=0;i<z.n;i++)out[i]+=w*z.restToken(i)/z.residualScale();
        }
    }catch(Split a){
        visit(z,d,path,len+1,w*(1.-a.p),out,counter);
        visit(z,d,path|(uint64_t(1)<<len),len+1,w*a.p,out,counter);
    }
}
}
extern "C" int integrate(int n,const double *p,const double *q,int h,int m,const int *ids,int count,double *out){
    if(n<3||n>10||count<1||count>720)return -1;
    try{
        Plan z(n,p,q,h,m);
        int counter=0;
        for(int i=0;i<count;i++){
            for(int j=0;j<3;j++)if(ids[3*i+j]<0||ids[3*i+j]>=n||!q[ids[3*i+j]])return -1;
            visit(z,ids+i*3,0,0,1.,out+i*n,counter);
        }
        return counter;
    }catch(...){return -2;}
}
