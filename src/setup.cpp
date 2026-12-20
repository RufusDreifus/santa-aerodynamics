// Altered FluidX3D setup, R01 wind tunnel, based on Dr. Moritz Lehmann's FluidX3D.
// A single OpenCL device. Run from an isolated case directory prepared by run.py.
#include "setup.hpp"
#include <fstream>
#include <iomanip>
static void require_ok(bool ok,const char* msg) {
 if(!ok){ std::cerr<<"\nR01: "<<msg<<std::endl; std::exit(2); }
}
void main_setup(){
 uint nx,ny,nz,steps,stride,zp,count;
 float dx;
 std::ifstream input("case.txt");
 require_ok(bool(input>>nx>>ny>>nz>>dx>>steps>>stride>>zp>>count),"read case.txt");
 require_ok(nx>=64 && ny>=48 && nz>=48 && zp<nz && dx>0.0f && steps && stride && count,"invalid setup");
 constexpr float U=100.0f/3.6f, ul=0.06f, density=1.34f, visc=1.25e-5f;
 units.set_m_kg_s(1.0f,ul,1.0f,dx,U,density);
 const float nu=units.nu(visc);
 LBM lbm(nx,ny,nz,nu);
 require_ok(lbm.get_Nx()==nx && lbm.get_Ny()==ny && lbm.get_Nz()==nz,"unexpected lattice extent");
 const ulong plane=ulong(nx)*ny, off=plane*zp;
 parallel_for(lbm.get_N(),[&](ulong n){
  uint x,y,z; lbm.coordinates(n,x,y,z);
  lbm.u.x[n]=-ul;
  if(!x||!y||!z||x+1==nx||y+1==ny||z+1==nz)lbm.flags[n]=TYPE_E;
 });
 std::ifstream mask("solid.u32",std::ios::binary);
 for(uint j=0;j<count;j++){
  uint i;require_ok(bool(mask.read((char*)&i,4)) && i<lbm.get_N() && lbm.flags[i]==0,"invalid or duplicate solid cell");
  lbm.flags[i]=TYPE_S|TYPE_X;
  lbm.u.x[i]=0.0f;
 }
 require_ok(mask.peek()==std::char_traits<char>::eof(),"trailing mask data");
 std::ofstream log("history.csv");
 log<<"step,t_s,drag_N,Fy_N,Fz_N,peak_abs_ux_over_U,mean_rho_slice\n"<<std::setprecision(9);
 std::ofstream fields("ux.f32",std::ios::binary);
 std::vector<float> sample(plane);
 lbm.run(0u,steps);
 for(uint t=0;t<steps;){
  const uint k=std::min(stride,steps-t);
  lbm.run(k,steps);t+=k;
  const float3 F=lbm.object_force(TYPE_S|TYPE_X);
  lbm.update_fields();
  auto& domain=*lbm.lbm_domain[0];
  domain.u.read_from_device(off,plane);
  domain.rho.read_from_device(off,plane);
  double rho_sum=0;uint nfluid=0;float peak=0;
  for(ulong j=0;j<plane;j++){
   const ulong i=off+j;
   if(lbm.flags[i]&TYPE_S){sample[j]=0.0f;continue;}
   const float ax=-lbm.u.x[i]/ul, r=lbm.rho[i];
   require_ok(std::isfinite(ax)&&std::abs(ax)<5.0f&&r>0.5f&&r<1.5f,"slice stability check failed");
   peak=std::max(peak,std::abs(ax));rho_sum+=r;nfluid++;sample[j]=ax;
  }
  require_ok(std::isfinite(F.x)&&std::isfinite(F.y)&&std::isfinite(F.z),"invalid force");
  fields.write((char*)sample.data(),plane*sizeof(float));fields.flush();
  log<<t<<','<<units.si_t(t)<<','<<-units.si_F(F.x)<<','<<units.si_F(F.y)<<','<<units.si_F(F.z)<<','<<peak<<','<<rho_sum/nfluid<<std::endl;
  require_ok(fields.good()&&log.good(),"write failed");
 }
 std::ofstream("complete.txt")<<steps<<"\n";
}
