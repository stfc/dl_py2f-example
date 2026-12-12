import numpy
from example.hook import MyApp, run

steps = []

def callback(*args) -> int:
    '''Push every atom along x'''

    steps.append(int(callback.obj.step[0]))
    callback.obj.forces[:,0] += 0.5

    return 0

positions = numpy.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.5]])

x = positions.copy()
v = numpy.zeros_like(x)
f = -x
f[:,0] += 0.5
for i in range(3):
    v += 0.5*0.1*f
    x += 0.1*v
    f  = -x
    f[:,0] += 0.5
    v += 0.5*0.1*f

for i in range(2):
    steps.clear()
    my_app = MyApp(positions, nsteps=3, dt=0.1, callback=callback)
    run(my_app)
    assert steps == [0, 1, 2, 3], f'steps are {steps} but should be [0, 1, 2, 3]'
    numpy.testing.assert_allclose(my_app.positions, x, rtol=0.0, atol=1E-12)

print('\n Hook example exiting normally.')


