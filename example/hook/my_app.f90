module my_app_module

    use iso_c_binding
    use DL_PY2F  , only : dictType, PyType, ptr2dict
    use my_module, only : my_state, my_code_run

    implicit none

    private
    public my_app_run, PyObj, PyCallback

    abstract interface
        integer(c_long) function callback() bind(c)
            import c_long
        endfunction callback
    endinterface

    type(dictType)     , pointer :: PyObj      => null()
    procedure(callback), pointer :: PyCallback => null()

    contains

    integer(c_int) function my_app_run(objPtr) bind(c) result(ierror)

        type(PyType), intent(in)  :: objPtr

        type(my_state)            :: state
        type(c_funptr)            :: pyfuncPtr
        real(kind=8)  , pointer   :: positions(:,:)
        integer                   :: ierr

        allocate(PyObj, source=ptr2dict(objPtr))

        nullify(PyCallback)
        if(PyObj%enquireKey('callback')) then
            call PyObj%get('callback', pyfuncPtr)
            call c_f_procpointer(pyfuncPtr, PyCallback)
        endif

        call PyObj%get('nsteps'   , state%nsteps)
        call PyObj%get('dt'       , state%dt)
        call PyObj%get('positions', positions)
        allocate(state%positions, source=positions)

        call my_code_run(state, ierr)

        positions = state%positions
        nullify(positions)

        call PyObj%finalise()
        deallocate(PyObj)
        nullify(PyCallback)

        ierror = int(ierr, c_int)

    endfunction my_app_run

endmodule my_app_module


subroutine my_hook(state, ierror)

    use iso_c_binding, only : c_long
    use my_module    , only : my_state
    use my_app_module, only : PyObj, PyCallback

    implicit none

    type(my_state) , intent(inout) :: state
    integer        , intent(out)   :: ierror

    real(kind=8)   , pointer       :: forces(:,:), energy(:)
    integer(kind=8), pointer       :: step(:)

    ierror = 0
    if(.not. associated(PyCallback)) return

    call PyObj%get('forces', forces)
    call PyObj%get('energy', energy)
    call PyObj%get('step'  , step)

    forces    = state%forces
    energy(1) = state%energy
    step(1)   = state%istep

    flush(6)
    ierror = int(PyCallback())

    state%forces = forces
    state%energy = energy(1)

    nullify(forces, energy, step)

endsubroutine my_hook




