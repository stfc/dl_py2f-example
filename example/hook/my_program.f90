program my_program

    use my_module, only : my_state, my_code_run

    implicit none

    type(my_state) :: state
    integer        :: ierror

    state%nsteps = 3
    state%dt     = 0.1d0
    allocate(state%positions(3,2))
    state%positions = reshape([ 1.0d0, 0.0d0, 0.0d0, 0.0d0, -1.0d0, 0.5d0 ], [ 3, 2 ])

    call my_code_run(state, ierror)
    if(ierror /= 0) error stop 1

endprogram my_program
