subroutine my_hook(state, ierror)

    use my_module, only : my_state

    implicit none

    type(my_state), intent(inout) :: state
    integer       , intent(out)   :: ierror

    print *, "my_hook (F): The dummy subroutine ran."
    ierror = 0

endsubroutine my_hook
