cmake_minimum_required(VERSION 3.25)
project(MonolithCore LANGUAGES CXX)

option(MONOLITH_DX11 "Build the full non-AVX DX11 executable" OFF)
get_filename_component(monolith "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
set(core "${monolith}/src/xrCore")
set(project_file "${core}/xrCore.vcxproj")

# The upstream DX11 solution maps xrCore to Release|x64.
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${project_file}")
file(STRINGS "${project_file}" project_lines)
foreach(line IN LISTS project_lines)
    if(line MATCHES "<ClCompile Include=\"([^\"]+)\"")
        string(REPLACE "\\" "/" source "${CMAKE_MATCH_1}")
        set(excluded FALSE)
    endif()
    if(DEFINED source)
        if(line MATCHES "<ExcludedFromBuild.*Release\\|x64.*>true</ExcludedFromBuild>")
            set(excluded TRUE)
        endif()
        if(line MATCHES "</ClCompile>|<ClCompile Include=.*[/]>")
            if(NOT excluded)
                list(APPEND core_sources "${core}/${source}")
            endif()
            unset(source)
        endif()
    endif()
endforeach()
if(NOT core_sources)
    message(FATAL_ERROR "No xrCore Release sources found in ${project_file}")
endif()

if(MONOLITH_DX11)
    enable_language(C RC)
    include(dx11.cmake)
endif()

add_library(xrCore STATIC ${core_sources})
set_target_properties(xrCore PROPERTIES
    CXX_STANDARD 17
    CXX_STANDARD_REQUIRED YES
    MSVC_RUNTIME_LIBRARY MultiThreadedDLL
)
target_include_directories(xrCore PRIVATE
    "${core}"
    "${monolith}/src/3rd party/optick-git/src"
    "${monolith}/src/3rd party"
    "${monolith}/src/3rd party/icu/include"
    "${monolith}/sdk/include"
    "${monolith}/sdk/include/OpenAutomate"
    "${monolith}/sdk/include/nvapi"
    "${monolith}/sdk/include/dxsdk"
)
target_compile_definitions(xrCore PRIVATE
    PROFILER_OPTICK PURE_ALLOC WIN32 NDEBUG _WINDOWS _USRDLL XRCORE_EXPORTS
    _SECURE_SCL=0 _VC80_UPGRADE=0x0710 _SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS
)
target_compile_options(xrCore PRIVATE /Zc:__cplusplus /Z7 /GS- /Gy /GF /EHs-c-)
if(CMAKE_CXX_COMPILER_ID STREQUAL "Clang")
    set(header_overlay "${CMAKE_CURRENT_SOURCE_DIR}/../.build/windows-headers.json")
    set_property(SOURCE ${core_sources} APPEND PROPERTY OBJECT_DEPENDS "${header_overlay}")
    # Produce ordinary COFF objects with embedded debug info for this first build.
    target_compile_options(xrCore PRIVATE
        /clang:-fno-operator-names
        /clang:-ivfsoverlay "/clang:${header_overlay}"
    )
    # The bundled LZO code still uses the legacy register keyword.
    set(lzo_sources ${core_sources})
    list(FILTER lzo_sources INCLUDE REGEX "/rt_lzo1x_[^/]+[.]cpp$")
    set_property(SOURCE ${lzo_sources} APPEND PROPERTY COMPILE_OPTIONS /clang:-Wno-register)
endif()
