import ctypes
import numpy
import os.path
from .. import dl_py2f, example_dirs

class MyApp(ctypes.Structure):
    '''Input and results of the existing code'''

    _kwargs = {
                'callback' : None,
                'dt'       : 0.0,
                'energy'   : numpy.zeros( 1,    dtype=numpy.float64),
                'forces'   : numpy.zeros((1,3), dtype=numpy.float64),
                'nsteps'   : 0,
                'positions': numpy.zeros((1,3), dtype=numpy.float64),
                'step'     : numpy.zeros( 1,    dtype=numpy.int64),
              }

    def __init__(self, positions, nsteps, dt, callback):
        '''Initialise'''

        self.positions = numpy.array(positions, dtype=numpy.float64)
        self.forces    = numpy.zeros_like(self.positions)
        self.energy    = numpy.zeros(1, dtype=numpy.float64)
        self.step      = numpy.zeros(1, dtype=numpy.int64)
        self.nsteps    = nsteps
        self.dt        = dt
        self.callback  = callback
        callback.obj   = self


def run(app):
    '''Run the existing code through the interface layer'''

    libmy_app = ctypes.CDLL(os.path.join(example_dirs.libdir, 'libmy_app.so'))
    handle    = dl_py2f.py2f(app, byref=True)

    ierror = libmy_app.my_app_run(handle)
    if ierror != 0:
        raise RuntimeError(f' >>> ERROR: my_app_run returned {ierror}.')


__all__ = 'MyApp', 'run'





