"""One-time rebuild of supplied voxel lists. Requires VTK and NumPy."""
import numpy as np,vtk
from vtk.util.numpy_support import vtk_to_numpy
from pathlib import Path
src=Path(__file__).resolve().parent/'geometry'
m=vtk.vtkSTLReader();m.SetFileName(str(src/'R01_CFD.stl'));m.Update()
lo,hi=np.array(m.GetOutput().GetBounds()).reshape(3,2).T
for rate in (25,30,40):
 h=1/rate
 a=np.floor(lo/h).astype(int)-2
 o=(a+0.5)*h
 n=np.ceil(hi/h-a).astype(int)+3
 q=vtk.vtkPolyDataToImageStencil();q.SetInputConnection(m.GetOutputPort());q.SetOutputWholeExtent(0,n[0]-1,0,n[1]-1,0,n[2]-1);q.SetOutputOrigin(*o);q.SetOutputSpacing(h,h,h);q.SetTolerance(0)
 j=vtk.vtkImageStencilToImage();j.SetInputConnection(q.GetOutputPort());j.SetInsideValue(1);j.SetOutsideValue(0);j.SetOutputScalarTypeToUnsignedChar();j.Update()
 b=vtk_to_numpy(j.GetOutput().GetPointData().GetScalars()).reshape(*n[::-1]).copy()
 coords=np.argwhere(b)[:,::-1]+a
 print(rate,len(coords),b.any(2).sum()*h*h)
 np.savetxt(src/f'body{rate}.csv',coords,fmt='%i',delimiter=',')
