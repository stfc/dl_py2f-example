# DL_PY2F Example

[![GNU](https://github.com/stfc/dl_py2f-example/actions/workflows/gnu.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/gnu.yml)
[![GNU -fdefault-integer-8](https://github.com/stfc/dl_py2f-example/actions/workflows/gnu-i8.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/gnu-i8.yml)
[![GNU (ARM64)](https://github.com/stfc/dl_py2f-example/actions/workflows/gnu-arm.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/gnu-arm.yml)
[![NVIDIA](https://github.com/stfc/dl_py2f-example/actions/workflows/nvidia.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/nvidia.yml)
[![NVIDIA -i8](https://github.com/stfc/dl_py2f-example/actions/workflows/nvidia-i8.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/nvidia-i8.yml)
[![Intel](https://github.com/stfc/dl_py2f-example/actions/workflows/intel.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/intel.yml)
[![Intel -i8](https://github.com/stfc/dl_py2f-example/actions/workflows/intel-i8.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/intel-i8.yml)
[![LLVM](https://github.com/stfc/dl_py2f-example/actions/workflows/llvm.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/llvm.yml)
[![LLVM -fdefault-integer-8](https://github.com/stfc/dl_py2f-example/actions/workflows/llvm-i8.yml/badge.svg)](https://github.com/stfc/dl_py2f-example/actions/workflows/llvm-i8.yml)

# About

This package contains a toy application which demonstrates how to use [`DL_PY2F`](https://github.com/stfc/dl_py2f) for the interoperability in both Python-to-Fortran and Fortran-to-Python ways. Its tests also check `DL_PY2F` with four compilers (see [What the tests check](#what-the-tests-check)). The `DL_PY2F` [Reference Manual](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md) describes installation, usage, supported data types, and MPI patterns.

## License

`DL_PY2F example` is open source and released under [GNU Lesser General Public License v3.0](https://www.gnu.org/licenses/lgpl-3.0.en.html). It is available for download from the [repository](https://github.com/stfc/dl_py2f-example).

## Citing `DL_PY2F`

Applications using `DL_PY2F` should cite:

You Lu and Thomas W. Keal, "DL_PY2F: A library for Python-Fortran interoperability", *Journal of Open Source Software*, **11**(123), 8992 (2026). https://doi.org/10.21105/joss.08992

## Project status

The Python-to-Fortran interoperability demonstrated in `DL_PY2F example` has been tested with gfortran 13.3.0, Flang 22.1.8, ifx 2026.2.1, and nvfortran 26.11, using pre-release versions of `DL_PY2F` 1.4.2 both built from source and installed with `pip`. The released `DL_PY2F` 1.4.2 from PyPI has also run in a full MPI application with the same versions of gfortran, Flang, and ifx. With nvfortran, fields of NumPy structured arrays must be retrieved and altered in the "safe mode" (`readonly=.true.`) due to a compiler bug (see [Pitfalls](#pitfalls)).

The minimum version of `DL_PY2F` for this example is 1.4.2. In 1.4.1, every `%get` with `readonly=.true.` leaked copies of the array, `%set` stored a `real(8)` scalar as a whole number (300.7 as 300.0), and `%get` of a callback from a key that held a nested object crashed without a message.

Please note that `DL_PY2F` currently supports Linux only. macOS is not supported, as the Fortran-to-Python layer relies on Linux-specific ELF and dynamic-linker facilities.

:warning: **Warning:** The Fortran-to-Python interoperability demonstrated in the second part of [`example/callback.py`](https://github.com/stfc/dl_py2f-example/blob/main/example/callback.py) is still in beta. With versions of `DL_PY2F` after 1.4.2, it has been tested with gfortran 13.3.0 and 15.2.0, Flang 22.1.8, ifx 2026.2.1, and nvfortran 26.11. `DL_PY2F` 1.4.2 reads wrong values without an error for many declarations with all four compilers.

# Getting started

## Required libraries and tools


| Tools & Libraries             | Min. version | Note |
|:------------------------------|:-------------|:-----|
| g++/gfortran                  | 11           |      |
| OR icpc/ifort                 | 17           | :warning: |
| OR icpx/ifx                   | 2024         | :warning: |
| OR clang++/flang              | 22           |      |
| OR nvc++/nvfortran            | 26.1         |      |
| cmake                         | 3.16         |      |
| python3-dev                   | 3.9          |      |
| python3-numpy                 | 1.21.5       |      |

:bulb: The above package names are based on Ubuntu Linux. They may vary on other
       operating systems.

:warning: The Fortran-to-Python method has been tested with ifx 2026.2.1, not with older ifx releases or with ifort.

## Compiling

### Using `DL_PY2F` source code

For compiling and running this example application with the source code of `DL_PY2F`, please follow the steps (bash environment assumed here)

1. Cloning the example package to, e.g., `my_copy` (you probably have done this already):

`$ git clone https://github.com/stfc/dl_py2f-example.git my_copy`

2. Navigating to the example package's source package (which contains this _README.md_ file):

`$ cd my_copy`

3. There is a subdirectory for an example application project:

`$ cd example`

4. Cloning `DL_PY2F` from the repository:

`$ git clone https://github.com/stfc/dl_py2f.git dl_py2f`

5. Making a directory for building

`$ mkdir build`

`$ cd build`

6. Configuring and compiling using cmake

`$ cmake -DFROM_SOURCE:BOOL=TRUE ..; make`

Please see the `bash` script [`compile_from_source.sh`](https://github.com/stfc/dl_py2f-example/blob/main/compile_from_source.sh) provided by the example package for this method.

### Using system-installed `DL_PY2F` (Debian only)

:heavy_exclamation_mark: **Caution:** `DL_PY2F` installed this way only works with application projects compiled with **gfortran** due to the precompiled dl_py2f.mod we shipped.

With this route the example builds on x86-64 only, as [`example/CMakeLists.txt`](https://github.com/stfc/dl_py2f-example/blob/main/example/CMakeLists.txt) looks for the installed `DL_PY2F` in `/lib/x86_64-linux-gnu` and `/usr/include/x86_64-linux-gnu`.

`DL_PY2F` has been published and deployed on [launchpad.net](https://launchpad.net/~dl-py2f/+archive/ubuntu/ppa) and is thus available for installing using `apt` for Debian-type systems (e.g., Ubuntu):

`$ sudo add-apt-repository ppa:dl-py2f/ppa`

`$ sudo apt update`

`$ sudo apt install dl-py2f`

:warning: Since Debian PPA does not allow underscore `_`, the package name published on [launchpad.net](https://launchpad.net/~dl-py2f/+archive/ubuntu/ppa) is **`dl-py2f`** but not `dl_py2f`.

:bulb: `sudo` access is required for installing system-wide packages using `apt`.

Compiling the example package is similar to the steps of the above method, just without cloning `DL_PY2F` or telling `cmake` to use its source code:

`$ git clone https://github.com/stfc/dl_py2f-example.git my_copy`

`$ cd my_copy`

`$ cd example`

`$ mkdir build`

`$ cd build`

`$ cmake ..; make`

Please see the `bash` script [`install_with_apt.sh`](https://github.com/stfc/dl_py2f-example/blob/main/install_with_apt.sh) provided by the example package for this method.

### Using PyPI-distributed `DL_PY2F`

`DL_PY2F` is also available as a [PyPI package](https://pypi.org/project/dl-py2f) and can be installed using the `pip` command. Define the compilers if you use GNU tools:

`$ export FC=gfortran; export CXX=g++`

or Intel ones:

`$ export FC=ifx; export CXX=icpx`

or Flang/Clang++

`$ export FC=flang-22; export CXX=clang++-22`

or NVIDIA HPC compilers[^b]:

`$ export FC=nvfortran; export CXX=nvc++`

[^b]: See [Pitfalls](#pitfalls) for fields of NumPy structured arrays with nvfortran.

We strongly recommend running it under a Python virtual environment, one for each set of compilers, e.g., for GNU compilers:

`$ python3 -m venv .venv_gnu`

`$ source .venv_gnu/bin/activate`

`$ pip install --upgrade pip`

`$ pip cache remove dl_py2f || true`

`$ pip install "dl_py2f>=1.4.2"`

`pip` compiles `DL_PY2F` from its source distribution with the compilers that `FC` and `CXX` name, and the library and module file that it builds work only with these compilers. `pip` keeps the wheel that it built in a cache directory that does not depend on the compilers, and a later installation of the same version takes this wheel without compiling `DL_PY2F` again. `pip cache remove dl_py2f` removes this wheel, and `|| true` keeps a script with `set -e` running when the `pip` cache is disabled, in which case `pip cache remove` exits with status 1. Check that `pip install` reports `Successfully installed dl_py2f-<version>` with the version that you expect.

Please see the `bash` script [`install_with_pip.sh`](https://github.com/stfc/dl_py2f-example/blob/main/install_with_pip.sh) provided by the example package for this method.

## Running

There is an exemplar user input script for launching the example project. To run it, please

1. Navigating to the example package's source package (which contains the current _README.md_ file):

`$ cd my_copy`

2. Define the environment variable `PYTHONPATH` for the example application project:

`$ export PYTHONPATH=$PWD`

3. Run as a user of your example application:

`$ python3 user_script.py`

:bulb: For using `DL_PY2F` in your own real project, there are more ways to organise the source package's structure.

## Cleaning

`$ cd example/build`

`$ make clean`

CMake records the compilers of the first `cmake` run in the build directory, and `make clean` above removes this record with the rest of the CMake configuration. Before building with other compilers, run `make clean`, or use a separate clone of the example (`my_copy`) for each set of compilers.

:bulb: The above-mentioned bash scripts contain all the above steps and are ready for executing. They stop at the first command that fails.

# What the tests check

Each Linux workflow in [`.github/workflows`](https://github.com/stfc/dl_py2f-example/tree/main/.github/workflows) clones the `main` branch of `DL_PY2F` at every run, builds the example with it, and runs two steps that test `DL_PY2F`. The job fails when either step exits with a non-zero status.

- **Test** runs `user_script.py`. During the run, [`example/callback.py`](https://github.com/stfc/dl_py2f-example/blob/main/example/callback.py) writes values into module variables of the Fortran code through `DL_DL` (Fortran-to-Python), the Fortran code compares 8 of them with the values given in [`example/your_code/your_code.f90`](https://github.com/stfc/dl_py2f-example/blob/main/example/your_code/your_code.f90) and counts the differences and a failed callback, and the script stops when the count is not 0. The script also checks the values that Fortran changed in the Python object (Python-to-Fortran).
- **DWARF regression test** runs [`.github/workflows/test_dwarf.py`](https://github.com/stfc/dl_py2f-example/blob/main/.github/workflows/test_dwarf.py) on `libexample.so` and `yourmodule.mod`. It reads the debug information that the compiler wrote into the library, and compares the module variables and the members of derived types that the debug information lists with what `DL_PY2F` parsed from `yourmodule.mod`, e.g., their names and the offsets of the members. It exits with status 1 when `DL_PY2F` cannot parse the module or when the library holds no debug information on variables.

The workflows compile the example with `-g` only for the DWARF regression test. `DL_PY2F` reads the module files and the dynamic symbol table of the library and needs no `-g` ([Reference Manual, Part 2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#part-2--fortran-to-python-interoperability)). The `intel-i8` workflow compiles without `-g` and has no DWARF step.

In tests with four compilers, copies of `DL_PY2F` with a deliberately broken module parser failed at least one of the two steps in every case.

# Pitfalls

The pitfalls below concern both routes, MPI, and the installation of `DL_PY2F`. Each one links to the related section of the `DL_PY2F` Reference Manual.

## Callbacks

- An exception raised inside a Python callback does not reach the Python code that called Fortran: `DL_PY2F` prints one line that begins with `>>> DL_PY2F ERROR:` (and the traceback with `debug > 0` in `py2f()`) and returns -1 to Fortran, and the process can still exit with status 0. Stop in Fortran when the callback returns a non-zero value ([Reference Manual 1.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#lifetime-and-error-handling)).
- Keep the object that `py2f()` returns in a variable or an attribute for as long as Fortran may call the callback, as a call after that object is freed can end in a segmentation fault. A NumPy array that Fortran uses through an alias must also stay alive ([Reference Manual 1.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#lifetime-and-error-handling)).
- Fortran and Python buffer their output separately. Flush unit 6 in Fortran before calling into Python, print with `flush=True` in Python, and flush stdout before a callback returns a failure or before `os._exit()`, which discards the buffer ([Reference Manual 3.4](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#34-common-pitfalls-and-reminders)).

## Objects and arrays

- `py2f()` reads the master structured array of a class from the attribute `_mega`, which was named `_master` before `DL_PY2F` 1.1.9. The class creates `_mega` itself, as the `size` setter in [`example/example.py`](https://github.com/stfc/dl_py2f-example/blob/main/example/example.py) does. For a class with `_fields` but without `_mega`, `py2f()` in `DL_PY2F` 1.4.2 raises `RuntimeError` with the message `has _fields but no master array _mega` ([Reference Manual 1.4](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#class-attributes-reference)).
- `py2f()` skips an entry of `_kwargs` whose type it does not support, and also a `@property` whose getter raises `KeyError` or `TypeError`. Fortran then does not find the key. Run `py2f(obj, debug=3)` once during development: it prints one warning for each skipped entry, and for such a property the warning wrongly gives its type as the reason ([Reference Manual 3.1](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#31-error-handling-and-diagnostics)).
- For a key that does not exist, the scalar getters and the callback getter stop with exit status 231, while the array getters, `getPyPtr`, the setters, `enquireShape`, and `enquireType` crash without a message. Call `enquireKey` first for any key that may be absent ([Reference Manual 3.1](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#31-error-handling-and-diagnostics)).
- A Python `int` reaches Fortran as `integer(c_long)` and an int64 NumPy array as `integer(kind=8)`, while the size of a default `integer` changes with `-i8` or `-fdefault-integer-8`. Declare every integer that passes between Fortran and Python with an explicit kind, and build and test with and without 8-byte default integers, as the `-i8` workflows of this example do ([Reference Manual 1.6](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#python-types)).
- With the default `readonly=.false.`, `%get` points a Fortran pointer at the NumPy buffer, and Fortran must nullify this pointer and never deallocate it. With `readonly=.true.`, `%get` allocates a copy, which Fortran must deallocate. Pass `%get` an unassociated pointer, as an array allocated beforehand is lost. Later changes on the Python side do not appear in the copy: take it after any callback that modifies the values, and write every changed value back with `%set` ([Reference Manual 1.2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#mode-b-safe-mode-explicit-copy-and-set)).
- In `DL_PY2F` 1.4.2 a `%get` of a `character` or `logical(c_bool)` value leaks up to 295 bytes at each call (`getChar`, `getCCharArray`, and `getCLogical`). Read such values once, outside any loop ([Reference Manual 3.2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#32-compatibility-and-limitations)).

## Fortran-to-Python

- Check every module variable that your Python code reads or writes against the values that Fortran prints, and repeat the check for each compiler and each set of compiler options, e.g., with and without `-i8` ([Reference Manual 2.5](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#25-verifying-fortran-to-python-reads)).
- Point `moddir` at the directory that holds the `.mod` files of the build whose library Python loads, here `example/build/modules`. `DL_PY2F` keeps the first file that it parses for a module and does not check that the file comes from the build of the loaded library ([Reference Manual 2.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#23-initialisation-and-teardown)).
- Create the `DL_DL` object once and keep it when Python reads Fortran variables more than once, as every new object parses the module files again ([Reference Manual 2.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#23-initialisation-and-teardown)).
- A Fortran array reads in Python with its dimensions reversed and indexed from 0, while an index inside the name passed to `getValue`, e.g., `'var_of_t04%t2ar02(5,4)'`, is a Fortran index. With `module`, `getValue` takes the type and the shape of a name in the module file from that file ([Reference Manual 2.2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#arrays-contiguity-and-strides)).
- A logical array reads as an integer array whose `.true.` elements hold 1 with gfortran and Flang, and -1 with ifx and nvfortran. Assign Python `bool` values to logical variables and arrays ([Reference Manual 2.2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#supported-intrinsic-types)).
- An assignment to the whole variable, e.g., `m.my_arr = ...`, pads a character value with blanks, and raises an exception for an integer outside the range of its kind, an array of another shape, a parameter, or a pointer to a section that is not contiguous ([Reference Manual 2.2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#reads-and-writes)).
- Spell the members of a derived type in lower case, e.g., `var_of_t04.cvar01` ([Reference Manual 2.4](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#24-api-reference)).

## MPI

- Under `mpirun` with one Python interpreter per rank, every rank runs its own callback, and the ranks can hold values that differ in the last digits. When the callback writes files or keeps state, let it do so on rank 0 only, and broadcast the inputs before each calculation and the results after it ([Reference Manual 3.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#model-a--one-python-interpreter-per-mpi-rank)).
- `DL_PY2F` makes no MPI calls and needs no `mpi4py`. The code that calls `MPI_Init` must also call `MPI_Finalize`. In an interface that Python may call more than once, guard `MPI_Init` with `MPI_Initialized`, and stop with an error when `MPI_Finalized` reports true, as MPI cannot start again in the same process ([Reference Manual 3.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#33-mpi--multi-instance-usage)).
- When the existing Fortran code calls `MPI_Finalize` itself, one process can run the existing code only once. Initialise MPI once, run the calculations, and finalise at exit, for example with one instance of the code kept in a Python object ([Reference Manual 3.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#general-notes)).
- On Ubuntu 24.04, `mpirun.mpich -n 2` starts two processes in which `MPI_Comm_size` returns 1, without an error. Run MPICH programs with the `mpirun` of Open MPI, and print the number of ranks at the start of every parallel run ([Reference Manual 3.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#general-notes)).
- `mpi.mod` can be read only by the compiler that built the MPI library. Use `include 'mpif.h'` or an MPI built by your compiler. Flang 22 rejects the Open MPI `mpif.h` of Ubuntu 24.04, which includes `mpif-sizeof.h`, and accepts the MPICH `mpif.h` of Ubuntu ([Reference Manual 3.3](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#general-notes)).

## Compilers and installation

- A later `pip install` of the same `DL_PY2F` version can take a wheel that other compilers built (see [Using PyPI-distributed `DL_PY2F`](#using-pypi-distributed-dl_py2f) and [Reference Manual, Method 2](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#method-2-pypi-recommended)).
- When the calling Fortran code is compiled with nvfortran 26.1 at `-O2` or `-O3`, or with nvfortran 26.11 at `-O2`, a `%get` with the default `readonly=.false.` returns wrong data for a field of a NumPy structured array and corrupts memory (`double free or corruption` at exit). With 26.1, contiguous arrays are not affected. Retrieve such fields with `readonly=.true.` under `#ifdef __NVCOMPILER`, write them back with `%set`, and deallocate the copy ([Reference Manual 3.4](https://github.com/stfc/dl_py2f/blob/main/REFERENCE_MANUAL.md#34-common-pitfalls-and-reminders)).

# Miscellaneous

## Support

Please raise an Issue on the [project's page](https://github.com/stfc/dl_py2f-example) if you have a question about the code.

## Contributing

Contributions are welcome in the form of Issue/PR on [github.com](https://github.com/stfc/dl_py2f-example). Commit every file that the build and the example need, and check this with a build from a fresh clone of your branch. Every test that you add must exit with a non-zero status when it fails. Make it fail once to confirm this.

## Acknowledgements

The `DL_PY2F` library was created during the redevelopment of [ChemShell](https://chemshell.org) as a Python-based package, which was funded by EPSRC under the grant [EP/K038419/1](https://gtr.ukri.org/projects?ref=EP/K038419/1). Ongoing support for the development of `DL_PY2F` as part of ChemShell is provided under EPSRC grants [EP/R001847/1](https://gtr.ukri.org/projects?ref=EP%2FR001847%2F1) and [EP/W014378/1](https://gtr.ukri.org/projects?ref=EP%2FW014378%2F1), and the [Computational Science Centre for Research Communities (CoSeC)](https://www.cosec.ac.uk), via the support provided to the [Materials Chemistry Consortium](https://mcc.hec.ac.uk). We acknowledge helpful discussions and suggestions for improvement from Paul Sherwood, Joseph Thacker, and Thomas Durrant.
