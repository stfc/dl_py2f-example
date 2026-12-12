set(CMAKE_Fortran_MODULE_DIRECTORY ${PROJECT_BINARY_DIR}/hook_modules)

add_library(my_module OBJECT my_module.f90)
set_target_properties(my_module PROPERTIES POSITION_INDEPENDENT_CODE ON)

add_library(my_code_placeholder SHARED my_code_placeholder.f90)
add_dependencies(my_code_placeholder my_module)

add_library(my_code SHARED $<TARGET_OBJECTS:my_module>)
set_target_properties(my_code PROPERTIES LINKER_LANGUAGE Fortran)
target_link_libraries(my_code PRIVATE my_code_placeholder)

add_executable(my_program my_program.f90)
target_link_libraries(my_program PRIVATE my_code my_code_placeholder)

add_library(my_app SHARED my_app.f90)
target_link_libraries(my_app PRIVATE my_code dl_py2f)
if(NOT FROM_SOURCE)
    target_link_directories(my_app PRIVATE ${Python_SITELIB}/dl_py2f /lib/x86_64-linux-gnu)
    target_include_directories(my_app PRIVATE ${Python_SITELIB}/dl_py2f /usr/include/x86_64-linux-gnu)
endif()

foreach(target my_module my_code_placeholder my_program my_app)
    target_compile_options(${target} PRIVATE -O2)
endforeach()

