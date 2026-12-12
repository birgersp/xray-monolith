"""Translate the pinned solution's DX11 x64 source lists and compile settings."""
import json
import os
from pathlib import Path
import re
import sys
from xml.etree import ElementTree

root = Path(sys.argv[1]).resolve()
solution_dir = root / "src"
solution_file = solution_dir / "engine-vs2026.sln"
if not solution_file.is_file():
    solution_file = solution_dir / "engine-vs2022.sln"
solution = solution_file.read_text()
output = Path(sys.argv[2])
output.mkdir(parents=True, exist_ok=True)


def quote(value):
    if isinstance(value, Path):
        value = "/work/" + value.relative_to(root).as_posix()
    return json.dumps(str(value), ensure_ascii=False)


def write(command, target, values):
    if values:
        lines.append(f"{command}({target}\n    " + "\n    ".join(map(quote, values)) + "\n)")


def active(node, config):
    condition = node.get("Condition")
    return not condition or condition.split("==")[-1].strip().strip("'") == config


def fields(nodes, config):
    values = {}
    for node in nodes:
        if active(node, config):
            values[node.tag] = (node.text or "").strip()
    return values


def parts(value):
    return [item.strip() for item in value.split(";") if item.strip() and not item.strip().startswith("%(")]


def actual_path(path):
    path = Path(os.path.normpath(path))
    if path.exists():
        return path
    parent = actual_path(path.parent)
    return next((item for item in parent.iterdir() if item.name.casefold() == path.name.casefold()), path) if parent.is_dir() else path


def include_dirs(value, project_dir):
    variables = {
        "SolutionDir": str(solution_dir) + "/",
        "ProjectDir": str(project_dir) + "/",
        "xrSdkDir": str(root / "sdk") + "/",
    }
    for item in parts(value):
        item = re.sub(r"\$\(([^)]+)\)", lambda m: variables.get(m[1], m[0]), item.replace("\\", "/"))
        if "$(" not in item:
            path = actual_path(project_dir / item)
            if path.is_dir():
                yield path


lines = [f"# Generated from {solution_file.name} and its project files."]
libraries = []
disabled = {"xrCore", "xrRender_R1", "xrRender_R2", "xrRender_R3"}
for name, relative, guid in re.findall(r'^Project\(".*?"\) = "([^"]+)", "([^"]+\.vcxproj)", "([^"]+)"', solution, re.M):
    build = re.search(re.escape(guid) + r"\.DX11\|x64\.Build\.0 = (.*)", solution)
    if name in disabled or not build:
        continue
    config = build[1].strip()
    path = actual_path(solution_dir / relative.replace("\\", "/"))
    project = ElementTree.parse(path).getroot()
    for node in project.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    compile_settings = fields(
        (setting for group in project.findall("ItemDefinitionGroup") if active(group, config)
         for compiler in group.findall("ClCompile") for setting in compiler),
        config,
    )
    target = {"xrEngine": "AnomalyDX11", "LuaJIT-2": "lua51"}.get(name, name)
    lines.append(f'set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS {quote(path)})')
    if name == "xrEngine":
        lines.append(f"add_executable({target} WIN32)")
    else:
        lines.append(f"add_library({target} STATIC)")
        libraries.append(target)
    sources = []
    script_sources = []
    for entry in project.findall("./ItemGroup/ClCompile"):
        if not active(entry, config):
            continue
        settings = fields(entry, config)
        if settings.get("ExcludedFromBuild", "").lower() == "true":
            continue
        source = actual_path(path.parent / entry.attrib["Include"].replace("\\", "/"))
        if not source.is_file():
            raise FileNotFoundError(f"{name}: {source}")
        if name == "xrGame" and settings.get("PrecompiledHeaderFile") == "pch_script.h":
            script_sources.append(source)
        else:
            sources.append(source)
        if settings.get("CompileAs") in {"CompileAsC", "CompileAsCpp"}:
            language = "C" if settings["CompileAs"] == "CompileAsC" else "CXX"
            lines.append(f"set_source_files_properties({quote(source)} PROPERTIES LANGUAGE {language})")
    write("target_sources", f"{target} PRIVATE", dict.fromkeys(sources))
    modules = [target]
    if script_sources:
        script_target = target + "_scripts"
        modules.append(script_target)
        lines.append(f"add_library({script_target} OBJECT)")
        write("target_sources", f"{script_target} PRIVATE", dict.fromkeys(script_sources))
        lines.append(f"target_sources({target} PRIVATE $<TARGET_OBJECTS:{script_target}>)")
    includes = dict.fromkeys(include_dirs(compile_settings.get("AdditionalIncludeDirectories", ""), path.parent))
    if compile_settings.get("PrecompiledHeader") == "Use" and actual_path(path.parent / "stdafx.h").is_file():
        includes.setdefault(path.parent, None)
    definitions = parts(compile_settings.get("PreprocessorDefinitions", ""))
    properties = fields(
        (setting for group in project.findall("PropertyGroup") if active(group, config)
         for setting in group),
        config,
    )
    definitions.extend({"MultiByte": ["_MBCS"], "Unicode": ["UNICODE", "_UNICODE"]}
                       .get(properties.get("CharacterSet"), []))
    for module in modules:
        write("target_include_directories", f"{module} PRIVATE", includes)
        write("target_compile_definitions", f"{module} PRIVATE", dict.fromkeys(definitions))
        lines.append(f"monolith_compile_settings({module})")
        if compile_settings.get("ExceptionHandling") == "false":
            lines.append(f'target_compile_options({module} PRIVATE "$<$<COMPILE_LANGUAGE:CXX>:/EHs-c->")')
        if compile_settings.get("ConformanceMode") == "true":
            lines.append(f'target_compile_options({module} PRIVATE "$<$<COMPILE_LANGUAGE:CXX>:/permissive->")')
        if "/std:c++latest" in compile_settings.get("AdditionalOptions", ""):
            lines.append(f"set_property(TARGET {module} PROPERTY CXX_STANDARD 23)")
    resources = [actual_path(path.parent / item.attrib["Include"].replace("\\", "/"))
                 for item in project.findall("./ItemGroup/ResourceCompile")
                 if active(item, config) and fields(item, config).get("ExcludedFromBuild") != "true"]
    if target == "AnomalyDX11":
        write("target_sources", f"{target} PRIVATE", resources)

lines.append("set(monolith_libraries " + " ".join(libraries) + ")")
generated = output / "dx11-projects.cmake"
contents = "\n".join(lines) + "\n"
if not generated.exists() or generated.read_text() != contents:
    generated.write_text(contents)

# cl.exe reports names with Windows casing even when a file has a different
# spelling on disk. Emit the on-disk paths for Ninja's case-sensitive depfile.
build = output.resolve().parent
trees = [
    root / "src",
    root / "sdk/include",
    build / "xwin/sdk/sdk/include",
    *(build / "msvc/toolchain/VC/Tools/MSVC").glob("*/include"),
]
spellings = {}
for tree in trees:
    for folder, _, files in os.walk(tree):
        for name in files:
            path = Path(folder) / name
            container = "/work/" + path.relative_to(root).as_posix()
            key = container.lower()
            if key not in spellings or not path.is_symlink():
                spellings[key] = container
(output / "header-case.tsv").write_text(
    "".join(f"{key}\t{value}\n" for key, value in sorted(spellings.items()))
)
