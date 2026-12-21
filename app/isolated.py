"""Python child for the restricted runner. Refuse execution if isolation fails."""

import ast, sys, resource, ctypes as c, errno, json, math


def isolate():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024**2,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    lib = c.CDLL("libseccomp.so.2")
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


def validate(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(
            node,
            (
                ast.Import,
                ast.ImportFrom,
                ast.ClassDef,
                ast.With,
                ast.Global,
                ast.Nonlocal,
                ast.AsyncFunctionDef,
                ast.AsyncWith,
                ast.TryStar,
            ),
        ):
            raise PermissionError()
        if isinstance(node, ast.Name) and (
            node.id.startswith("_")
            and node.id not in ("_", "__name__")
            or node.id
            in "exec open input globals eval compile __import__ getattr setattr vars object type sys os subprocess socket ctypes".split()
        ):
            raise PermissionError()
        if isinstance(node, ast.Attribute) and (
            not isinstance(node.ctx, ast.Load)
            or node.attr
            not in "upper lower join append pop items get keys values replace split strip sort add extend reverse index count sqrt sin cos factorial pi floor ceil log isqrt exp".split()
        ):
            raise PermissionError()
        if isinstance(node, ast.FunctionDef) and (
            node.decorator_list or node.name.startswith("__")
        ):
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
        isolate()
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
