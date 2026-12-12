module my_module

    implicit none

    private
    public my_state, my_code_run

    type my_state
        integer(kind=8)           :: nsteps = 0
        integer(kind=8)           :: istep  = 0
        real(kind=8)              :: dt     = 0.0d0
        real(kind=8)              :: energy = 0.0d0
        real(kind=8), allocatable :: positions(:,:)
        real(kind=8), allocatable :: velocities(:,:)
        real(kind=8), allocatable :: forces(:,:)
    endtype my_state

    contains

    subroutine my_code_run(state, ierror)

        type(my_state), intent(inout) :: state
        integer       , intent(out)   :: ierror

        integer(kind=8)               :: istep

        interface
            subroutine my_hook(state, ierror)
                import my_state
                type(my_state), intent(inout) :: state
                integer       , intent(out)   :: ierror
            endsubroutine my_hook
        endinterface

        allocate(state%velocities, source=0.0d0*state%positions)
        allocate(state%forces    , mold=state%positions)

        do istep = 0, state%nsteps
            state%istep = istep
            if(istep > 0) then
                state%velocities = state%velocities + 0.5d0*state%dt*state%forces
                state%positions  = state%positions  + state%dt*state%velocities
            endif
            state%forces = -state%positions
            state%energy = 0.5d0*sum(state%positions**2)
            call my_hook(state, ierror)
            if(ierror /= 0) return
            if(istep > 0) state%velocities = state%velocities + 0.5d0*state%dt*state%forces
            print '(a,i0,a,f14.10)', ' my_code_run (F): step ', istep, ', energy ', state%energy
        enddo
        flush(6)

    endsubroutine my_code_run

endmodule my_module




