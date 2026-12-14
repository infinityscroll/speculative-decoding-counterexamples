// Experimental double-precision three-proposal implementation. No floating-point guarantee.
#include <algorithm>
#include <array>
#include <vector>
#include <random>
#include <cmath>
#include <numeric>
#include <stdexcept>
#include <limits>
#include <cstdint>
using std::vector;
namespace {
struct Atom {
    int lo;
    double w0, w1;  // total p+q sent to the two neighboring ratios
};
struct Cell {
    double p=0,q=0,offer=0;
    int token=-1;
};
struct Block {int l,r; double mass,rate;};
struct Plan {
    int n,m;
    const double *p,*q;
    vector<int> big,key,rank;
    vector<Cell> cells;
    vector<double> slack;
    double sp=0,sq=0,residual=0,offered=0;
    Atom split(int i)const{
        double a=p[i]/sp,d=q[i]/sq,w=a+d;
        if(!d)return {m-1,0.,a};
        if(!a)return {0,d,0.};
        // Compute smaller coordinate directly for probabilities near either endpoint.
        if(a<=d){
            int l=std::min(m-1,int(m*a/w));
            double b=std::clamp(std::fma(-double(l),w,m*a),0.,w);
            return {l,w-b,b};
        }
        int j=std::min(m-1,int(m*d/w));
        double b=std::clamp(std::fma(-double(j),w,m*d),0.,w);
        return {m-1-j,b,w-b};
    }
    Plan(int N,const double *P,const double *Q,int h,int M):n(N),m(M),p(P),q(Q),big(n,-1){
        if(h<0||h>1024||m<1||m>4096)throw 1;
        vector<int> head;
        auto cmp=[&](int i,int j){return q[i]>q[j] || (q[i]==q[j] && i<j);};
        int support=0;
        for(int i=0;i<n;i++){
            if(!(p[i]>=0 && q[i]>=0))throw 1;
            sp+=p[i];sq+=q[i];
            if(!q[i])continue;
            ++support;
            if(h==0)continue;
            if(int(head.size())<h){
                head.push_back(i);std::push_heap(head.begin(),head.end(),cmp);
            }else if(q[i]>q[head.front()]){
                std::pop_heap(head.begin(),head.end(),cmp);
                head.back()=i;std::push_heap(head.begin(),head.end(),cmp);
            }
        }
        if(support<3||!(sp>0&&sq>0&&std::isfinite(sp)&&std::isfinite(sq)))throw 1;
        std::sort(head.begin(),head.end());
        key.reserve(m+head.size());
        cells.resize(m+head.size()+1);rank.resize(cells.size(),-1);
        for(int i:head){
            int j=int(key.size())+m+1;
            big[i]=j;cells[j]={p[i]/sp,q[i]/sq,0.,i};key.push_back(j);
        }
        vector<double> total(m+1);
        for(int i=0;i<n;i++)if(big[i]<0){
            Atom a=split(i);
            total[a.lo]+=a.w0;total[a.lo+1]+=a.w1;
        }
        residual=total[m];
        for(int j=0;j<m;j++)if(total[j]>0){
            cells[j].p=total[j]*j/m;
            cells[j].q=total[j]*(m-j)/m;
            if(cells[j].q>0)key.push_back(j);
        }
        std::sort(key.begin(),key.end(),[this](int i,int j){
            const auto &a=cells[i],&b=cells[j];
            double x=a.p/a.q,y=b.p/b.q;
            return x<y || (x==y && i<j);
        });
        int size=int(key.size());
        for(int j=0;j<size;j++)rank[key[j]]=j;
        // The CDF has the form L^3 + A L^2 + B L + C. Form positive increments.
        vector<int> prior;
        double A=0.,B=0.,L=0.,pair=0.,W=0.,sum=0.;
        vector<double> inc(size);
        for(int r=0;r<size;r++){
            int id=key[r];
            double x=cells[id].q;
            if(id<m){
                inc[r]=x*(3*L*(L+x)+x*x+A*(2*L+x)+B);
                L+=x;
            }else{
                double hx=1./remaining(id),a=x*(1.+hx+hx*hx),b=0.,c=pair*x;
                for(int j:prior){
                    double y=cells[j].q,hy=1./remaining(j);
                    double d=x*y*(hx+hy)/remaining(id,j);
                    b+=d+x*y*(hx+hy+hx*hx+hy*hy);
                    double rem=W-y;
                    if(rem<1e-6){
                        rem=0.;for(int z:prior)if(z!=j)rem+=cells[z].q;
                    }
                    c+=d*rem;
                    pair+=d;
                }
                inc[r]=(a*L+b)*L+c;
                W+=x;A+=a;B+=b;prior.push_back(id);
            }
            sum+=inc[r];
        }
        if(!(std::abs(sum-1)<1e-7))throw 2;
        slack.assign(size+1,0.);
        vector<double> raised(size);
        double carry=0;
        for(int r=0;r<size;r++){
            inc[r]/=sum;
            double a=cells[key[r]].p;
            raised[r]=std::max(a,inc[r]-carry);
            carry=std::max(0.,carry+a-inc[r]);
        }
        for(int r=size-1;r>=0;r--){
            Cell &g=cells[key[r]];
            double avail=inc[r]+slack[r+1];
            g.offer=std::min(raised[r],avail);
            slack[r]=std::max(0.,avail-g.offer);
            residual+=std::max(0.,g.p-g.offer);
            offered+=std::min(g.p,g.offer);
        }
        if(!(std::abs(offered+residual-1)<1e-8 && slack[0]<1e-8))throw 2;
        slack[0]=0.;
    }
    double remaining(int i,int j=-1)const{
        double s=1.-cells[i].q-(j<0?0.:cells[j].q);
        if(s<1.e-3){
            s=0.;for(int x:key)if(x!=i&&x!=j)s+=cells[x].q;
        }
        return s;
    }
    double unused(const int* prev,int len,bool onlyHeavy)const{
        double s=1.;
        for(int t=0;t<len;t++)if(!onlyHeavy||big[prev[t]]>=0)s-=q[prev[t]]/sq;
        if(s<1.e-3){
            s=0.;
            for(int i=0;i<n;i++)if((onlyHeavy && big[i]<0)||std::find(prev,prev+len,i)==prev+len)s+=q[i]/sq;
        }
        return s;
    }
    template<class RNG> Block chooseBlock(int top,RNG& u)const{
        int l=top,r=top+1;
        while(l>0&&slack[l]>0)--l;
        while(r<int(key.size())&&slack[r]>0)++r;
        vector<Block> stack;
        stack.reserve(r-l);
        vector<double> v(slack.begin()+l,slack.begin()+r+1);
        for(int j=r-1;j>=l;j--){
            auto &a=cells[key[j]];
            stack.push_back({j,j+1,a.q,a.offer/a.q});
        }
        while(stack.size()>1){
            Block left=stack.back();stack.pop_back();
            Block &right=stack.back();
            double &s=v[left.r-l];
            if(s<=0){
                if(top<left.r)return left;
                continue;
            }
            double a=(right.rate-left.rate)*left.mass*(right.mass/(left.mass+right.mass));
            if(a<=0.){
                right.rate=(left.rate*left.mass+right.rate*right.mass)/(left.mass+right.mass);
                right.mass+=left.mass;right.l=left.l;
                continue;
            }
            double b=s;
            bool contact=false;
            if(stack.size()>1){
                double lim=std::max(0.,(stack[stack.size()-2].rate-right.rate)*right.mass);
                if(lim<=b){contact=true;b=lim;}
            }
            if(u(b/(a+b))){
                right.rate=(left.rate*left.mass+right.rate*right.mass)/(left.mass+right.mass);
                right.mass+=left.mass;right.l=left.l;
                continue;
            }
            left.rate-=b/left.mass;
            if(contact){
                Block qright=right;
                stack.pop_back();stack.back().l=qright.l;stack.back().mass+=qright.mass;
            }else right.rate+=b/right.mass;
            s-=b;
            if(s>0.)stack.push_back(left);
            else if(top<left.r)return left;
        }
        return stack.back();
    }
    double restToken(int i)const{
        // A tiny reserve overflow can leave no representable positive target residual.
        // In this numeric path alone the rejection then draws directly from p.
        if(residual<1.e-13)return p[i]/sp;
        auto h=[&](int j){auto &c=cells[j];return c.p>c.offer?(c.p-c.offer)/c.p:0.;};
        if(big[i]>=0)return (p[i]/sp)*h(big[i]);
        Atom a=split(i);
        return (a.w0*a.lo*h(a.lo)+a.w1*(a.lo+1)*(a.lo+1==m?1.:h(a.lo+1)))/m;
    }
    template<class RNG> int draw(const int *drafts,RNG &u)const{
        int pos=0,x[3],g[3],t[3],top=-1;
        double rates[4]={1.,0.,0.,0.};
        for(int a=0;a<3;a++){
            int j=-1;
            if(a){
                double y=rates[a];
                for(int b=0;b<pos;b++){
                    int i=drafts[b];
                    if(big[i]<0){
                        double w=q[i]/sq;
                        if(u(w/y)){j=i;break;}
                        y-=w;
                    }
                }
            }
            if(j<0)j=drafts[pos++];
            x[a]=j;
            int ix=big[j];
            if(ix<0){
                Atom z=split(j);
                double x0=z.w0*(m-z.lo),x1=z.w1*(m-z.lo-1);
                ix=z.lo+int(x1>0 && u(x1/(x0+x1)));
            }
            if(rank[ix]<0)throw 2;
            g[a]=ix;t[a]=rank[ix];top=std::max(top,t[a]);
            rates[a+1]=rates[a]-(ix>=m?cells[ix].q:0);
            if(rates[a+1]<1.e-3)rates[a+1]=unused(drafts,pos,true);
        }
        Block b=chooseBlock(top,u);
        int start=0;
        while(t[start]<b.l)++start;
        int winner=start;
        if(b.r<int(key.size()) && start<2){
            double outside=0.;
            for(int j=b.r;j<int(key.size());j++)outside+=cells[key[j]].q;
            double cut=b.mass;
            for(int j=start+1;j<3;j++){
                if(t[j]<b.l||g[j]<m)continue;
                double w=cells[g[j]].q;
                if(!u(w/cut)){cut-=w; continue;}
                double keep=outside/rates[3];
                if(g[start]>=m){
                    double f=cells[g[start]].q;
                    if(f>=w)break;
                    double v[4]={0,1,1,1};
                    for(int r=3;r>j;r--)for(int a=1;a<=j-start;a++){
                        double h=rates[j+1-a]*f/(w-f);
                        v[a]=(rates[r]*v[a]+h*v[a-1])/(rates[r]+h);
                    }
                    keep*=v[j-start];
                }
                if(u(keep))winner=j;
                break;
            }
        }
        auto &z=cells[g[winner]];
        if(z.p>0. && (z.p>=z.offer || u(z.p/z.offer)))return x[winner];
        return -1;
    }
    double residualScale()const{return residual<1.e-13?1.:residual;}
    int fallback(double sample)const{
        double target=sample*residualScale();
        int last=-1;
        for(int i=0;i<n;i++){
            double v=restToken(i);
            if(v>0){last=i;target-=v;if(target<0)return i;}
        }
        if(last<0)throw 2;
        return last;
    }
};
}
extern "C" int clustered(int n,const double *p,const double *q,int h,int m,const int *ids,int count,uint64_t seed,double *output,int *result){
    if(n<3||count<0)return -1;
    try{
        Plan plan(n,p,q,h,m);
        output[0]=plan.offered;output[1]=plan.residual;
        std::mt19937_64 engine(seed);
        auto uniform=[&](){return double(engine()>>11)*0x1.0p-53;};
        auto rng=[&](double x){return uniform()<x;};
        for(int i=0;i<count;i++){
            const int *d=ids+i*3;
            for(int j=0;j<3;j++)if(d[j]<0||d[j]>=n||!q[d[j]]||std::find(d,d+j,d[j])!=d+j)return -1;
            result[i]=plan.draw(d,rng);
            if(result[i]<0)result[i]=plan.fallback(uniform());
        }
        return 0;
    }catch(int e){return -e;}catch(...){return -3;}
}
