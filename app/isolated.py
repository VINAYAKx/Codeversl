"""Python child for the restricted runner. Refuse execution if isolation fails."""

import ast, sys, ctypes as c, errno, json, math


def windows_job(limit):
    # The job lives for the lifetime of this child. No inheritable handles.
    from ctypes import wintypes as w

    size = c.c_size_t

    class Limits(c.Structure):
        _fields_ = [
            ("process_time", c.c_int64),
            ("job_time", c.c_int64),
            ("flags", w.DWORD),
            ("low", size),
            ("high", size),
            ("count", w.DWORD),
            ("affinity", size),
            ("priority", w.DWORD),
            ("scheduling", w.DWORD),
        ]

    class Extended(c.Structure):
        _fields_ = [
            ("basic", Limits),
            ("io", c.c_uint64 * 6),
            ("memory", size),
            ("total", size),
            ("peak", size),
            ("peak_job", size),
        ]

    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = w.HANDLE
    k.GetCurrentProcess.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    job = k.CreateJobObjectW(None, None)
    options = Extended()
    options.basic.flags = 0x100 | 0x2  # PROCESS_MEMORY | PROCESS_TIME
    options.memory = limit
    options.basic.process_time = 30_000_000
    if (
        not job
        or not k.SetInformationJobObject(job, 9, c.byref(options), c.sizeof(options))
        or not k.AssignProcessToJobObject(job, k.GetCurrentProcess())
    ):
        raise OSError(c.get_last_error())


def isolate():
    size = 256 * 1024**2
    if sys.platform == "win32":
        windows_job(size)
        return "restricted"
    import resource

    def cap(key, value):
        hard = resource.getrlimit(key)[1]
        resource.setrlimit(
            key, (value if hard == resource.RLIM_INFINITY else min(value, hard),) * 2
        )

    cap(resource.RLIMIT_CORE, 0)
    cap(resource.RLIMIT_CPU, 3)
    cap(resource.RLIMIT_FSIZE, 0)
    # Darwin's shared cache alone can exceed 256 MiB of virtual address space.
    cap(resource.RLIMIT_DATA if sys.platform == "darwin" else resource.RLIMIT_AS, size)
    if sys.platform != "linux":
        return "restricted"
    try:
        lib = c.CDLL("libseccomp.so.2")
    except OSError:
        return "restricted"
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    ctx = c.c_void_p(lib.seccomp_init(0x50000 | errno.EPERM))
    if not ctx:
        raise RuntimeError()
    for name in "write exit exit_group rt_sigreturn brk munmap mmap mremap madvise futex clock_gettime getpid gettid sigaltstack".split():
        n = lib.seccomp_syscall_resolve_name(name.encode())
        if n < 0 or lib.seccomp_rule_add(ctx, 0x7FFF0000, n, 0):
            raise RuntimeError()
    if lib.seccomp_load(ctx):
        raise RuntimeError()
    lib.seccomp_release(ctx)
    return "seccomp"


# Deny new syntax by default. No reflection, attribute writes, decorators,
# annotations, imports, exceptions, format strings or ambient builtins.
SYNTAX = tuple(
    getattr(ast, t)
    for t in """
Module FunctionDef arguments arg Assign AugAssign For While Break Continue If Return
Assert Pass Expr BoolOp BinOp UnaryOp IfExp Dict Set ListComp SetComp DictComp
GeneratorExp comprehension Compare Call Constant Attribute Subscript Name List
Tuple Slice Load Store And Or Add Sub Mult Div Mod Pow FloorDiv Not USub UAdd
Eq NotEq Lt LtE Gt GtE Is IsNot In NotIn BitAnd BitOr BitXor LShift RShift
""".split()
)
METHODS = set(
    "upper lower join append pop items get keys values replace split strip sort add extend reverse index count sqrt sin cos factorial pi floor ceil log isqrt exp".split()
)
BANNED = set(
    "exec open input globals eval compile getattr setattr vars object type sys os subprocess socket ctypes".split()
)


def validate(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, SYNTAX):
            raise PermissionError()
        if isinstance(node, ast.Name) and (
            node.id in BANNED
            or node.id.startswith("_")
            and node.id not in ("_", "__name__")
        ):
            raise PermissionError()
        if isinstance(node, ast.Attribute) and (
            not isinstance(node.ctx, ast.Load) or node.attr not in METHODS
        ):
            raise PermissionError()
        if isinstance(node, ast.FunctionDef) and (
            node.decorator_list
            or node.name.startswith("_")
            or node.returns
            or getattr(node, "type_params", None)
        ):
            raise PermissionError()
        if isinstance(node, ast.arg) and (node.annotation or node.arg.startswith("__")):
            raise PermissionError()
        if isinstance(node, ast.comprehension) and node.is_async:
            raise PermissionError()
    return compile(tree, "<isolated>", "exec", optimize=0)


def main():
    data = json.loads(sys.stdin.buffer.read())
    allowed = {
        k: getattr(sys.modules["builtins"], k)
        for k in "abs min max sum list tuple sorted round int float str len dict print bool set range zip all any map filter enumerate pow reversed Exception ValueError AssertionError".split()
    }
    scope = {"__builtins__": allowed, "math": math, "__name__": "__main__"}
    try:
        sys.stderr.write(isolate())
    except Exception:
        return 70
    try:
        code = validate(data[0])
        tests = validate(data[1])
        exec(code, scope)
        exec(tests, scope)
        return 0
    except PermissionError:
        return 65
    except SyntaxError:
        return 66
    except MemoryError:
        return 67
    except AssertionError:
        return 68
    except BaseException:
        return 69


if __name__ == "__main__":
    sys.exit(main())
