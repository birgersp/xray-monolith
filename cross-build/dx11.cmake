function(monolith_compile_settings target)
    set_target_properties(${target} PROPERTIES
        CXX_STANDARD 17
        CXX_STANDARD_REQUIRED YES
        MSVC_RUNTIME_LIBRARY MultiThreadedDLL
    )
    target_include_directories(${target} PRIVATE
        "${monolith}/src/3rd party"
        "${monolith}/src/3rd party/icu/include"
        "${monolith}/sdk/include"
        "${monolith}/sdk/include/OpenAutomate"
        "${monolith}/sdk/include/nvapi"
        "${monolith}/sdk/include/dxsdk"
    )
    target_compile_definitions(${target} PRIVATE
        _VC80_UPGRADE=0x0710 _SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS
    )
    target_compile_options(${target} PRIVATE
        "$<$<COMPILE_LANGUAGE:C,CXX>:/Z7;/GS-;/Gy;/GF;/W1>"
        "$<$<COMPILE_LANGUAGE:CXX>:/Zc:__cplusplus>"
    )
    if(CMAKE_CXX_COMPILER_ID STREQUAL "Clang")
        target_compile_options(${target} PRIVATE
            "$<$<COMPILE_LANGUAGE:C,CXX>:/clang:-fno-operator-names;/clang:-Wno-register;/clang:-ivfsoverlay;/clang:${CMAKE_CURRENT_SOURCE_DIR}/../.build/windows-headers.json>"
        )
    endif()
endfunction()

include("${CMAKE_CURRENT_SOURCE_DIR}/../.build/dx11-metadata/dx11-projects.cmake")

target_precompile_headers(xrGame PRIVATE
    "$<$<COMPILE_LANGUAGE:CXX>:${monolith}/src/xrGame/StdAfx.h>"
)
target_precompile_headers(xrGame_scripts PRIVATE
    "$<$<COMPILE_LANGUAGE:CXX>:${monolith}/src/xrServerEntities/pch_script.h>"
)
target_precompile_headers(xrRender_R4 PRIVATE
    "$<$<COMPILE_LANGUAGE:CXX>:${monolith}/src/Layers/xrRenderPC_R4/stdafx.h>"
)

set(lua_src "${monolith}/src/3rd party/luajit-2/src")
set(lua_generated "${CMAKE_CURRENT_BINARY_DIR}/luajit")
set(lua_outputs lj_vm.obj lj_bcdef.h lj_ffdef.h lj_libdef.h lj_recdef.h lj_folddef.h)
list(TRANSFORM lua_outputs PREPEND "${lua_generated}/")
file(GLOB lua_generator_inputs CONFIGURE_DEPENDS
    "${lua_src}/*.c" "${lua_src}/*.h" "${lua_src}/*.dasc" "${lua_src}/host/*"
    "${lua_src}/../dynasm/*.lua"
)
add_custom_command(OUTPUT ${lua_outputs}
    COMMAND bash "${CMAKE_CURRENT_SOURCE_DIR}/generate-luajit.sh" "${lua_src}" "${lua_generated}"
    DEPENDS ${lua_generator_inputs} "${CMAKE_CURRENT_SOURCE_DIR}/generate-luajit.sh"
    VERBATIM
)
target_sources(lua51 PRIVATE ${lua_outputs})
set_source_files_properties("${lua_generated}/lj_vm.obj" PROPERTIES EXTERNAL_OBJECT TRUE)
target_include_directories(lua51 PRIVATE "${lua_generated}")

set(rc_include "${CMAKE_CURRENT_BINARY_DIR}/resource-includes")
file(MAKE_DIRECTORY "${rc_include}")
file(CREATE_LINK "${XWIN_ROOT}/sdk/include/um/winresrc.h" "${rc_include}/WinResRC.h" SYMBOLIC)
target_compile_options(AnomalyDX11 PRIVATE
    "$<$<COMPILE_LANGUAGE:RC>:/I${rc_include};/I${XWIN_ROOT}/sdk/include/um;/I${XWIN_ROOT}/sdk/include/shared>"
)

set(legacy "${monolith}/sdk/libraries/x64")
set(win_libs "${XWIN_ROOT}/sdk/lib/um/x86_64")
# Match the exact spelling used by the renderer's linker directive.
file(CREATE_LINK "${legacy}/d3dcompiler.lib"
    "${CMAKE_CURRENT_BINARY_DIR}/D3DCompiler.lib" SYMBOLIC)
target_link_directories(AnomalyDX11 PRIVATE
    "${CMAKE_CURRENT_BINARY_DIR}" "${legacy}" "${win_libs}"
    "${XWIN_ROOT}/crt/lib/x86_64" "${XWIN_ROOT}/sdk/lib/ucrt/x86_64"
)
target_link_options(AnomalyDX11 PRIVATE /DEBUG /OPT:REF /OPT:ICF
    "/MANIFESTINPUT:${monolith}/src/xrEngine/as-invoker-manifest-part.xml"
)
target_link_libraries(AnomalyDX11 PRIVATE xrCore ${monolith_libraries}
    "${monolith}/src/3rd party/stackwalker/lib/StackWalker.lib"
    vfw32 winmm ws2_32 d3d11 dxgi dbghelp version cfgmgr32
)
