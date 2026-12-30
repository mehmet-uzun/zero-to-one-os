# Python error patterns

Explanations only; changing code is `debug-root-cause` (build and dependency failures: `build-fixer`). In a traceback the exception is on the **last** line and the application frames are above it.

| Signature | Means | Likely causes | Where to look |
|---|---|---|---|
| `ModuleNotFoundError: No module named '{module}'` | the interpreter cannot find the package | not installed in **this** interpreter, virtual environment not active, wrong Python version, typo | `which python`, `python -m pip show {module}`, `echo $VIRTUAL_ENV` |
| `ImportError: cannot import name '{name}' from '{module}'` | the module exists, the name does not | circular import (partially initialised module), renamed API after an upgrade, typo | `print(dir(module))`, the installed version, the import order of the two modules |
| `AttributeError: module '{module}' has no attribute '{attr}'` | wrong module loaded | a local file shadows a standard or installed module (`json.py`, `random.py`), version mismatch | `print({module}.__file__)` |
| `AttributeError: 'NoneType' object has no attribute '{attr}'` | a value is `None` where an object was expected | function without `return`, `dict.get` miss, failed lookup returning `None` | where the variable was assigned; the function that produced it |
| `TypeError: 'NoneType' object is not subscriptable` | indexing `None` | same as above | same as above |
| `TypeError: '{type}' object is not callable` | calling a non-function | a variable shadows a built-in (`list = [...]`, `str = ...`), property used as a method | assignments to built-in names in the scope |
| `TypeError: unsupported operand type(s) for {op}: '{a}' and '{b}'` | mixed types in an operation | string from input, JSON or environment where a number was expected | the origin of each operand |
| `TypeError: {f}() missing 1 required positional argument` / `got an unexpected keyword argument` | call does not match the signature | API changed in an upgrade, method called on the class instead of an instance | the function signature in the installed version |
| `KeyError: '{key}'` | dictionary key absent | typo, data shape changed, optional field | the data source; whether the key is optional |
| `IndexError: list index out of range` | index beyond length | empty list, off-by-one | the list's length at that point |
| `ValueError: invalid literal for int() with base 10: '{s}'` | string is not an integer | empty string, float string, stray whitespace or unit | the raw value (`repr()`) |
| `ValueError: too many values to unpack (expected {n})` / `not enough values` | unpacking mismatch | data has a different number of items than assumed | the iterable's actual length and shape |
| `FileNotFoundError: [Errno 2] No such file or directory: '{path}'` | path missing | relative path against an unexpected working directory | `os.getcwd()`, `Path(__file__).parent / ...` |
| `PermissionError: [Errno 13] Permission denied` | OS refused access | file owned by another user, read-only location | `ls -la`, where the program is allowed to write |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte 0x{xx}` | bytes are not UTF-8 | a different encoding, a binary file read as text | the file's real encoding; open in binary to inspect |
| `json.decoder.JSONDecodeError: Expecting value: line 1 column 1` | input is not JSON | empty body, HTML error page, BOM | `repr(text[:200])` and the HTTP status |
| `RecursionError: maximum recursion depth exceeded` | unbounded recursion | missing base case, cyclic data structure | the repeated frame; raising the limit only hides it |
| `RuntimeError: Event loop is closed` / `This event loop is already running` | event loop lifecycle misuse | running a loop inside a running loop, using a loop after close | where loops are created; prefer one `asyncio.run()` entry |
| `RuntimeError: cannot reuse already awaited coroutine` | one coroutine object awaited twice | storing a coroutine and awaiting it again | create a new coroutine per await, or wrap it in a task |
| `RuntimeError: dictionary changed size during iteration` | mutated while iterating | deleting or adding keys in the loop | iterate over `list(d.items())` copies |

## Framework and training-time errors

Django startup and migration errors (`ImproperlyConfigured`, `AppRegistryNotReady`, migration graph conflicts) and deep-learning training errors (tensor shape, device placement, autograd, GPU memory) are covered, with their fix directions, in the Python section of the `build-fixer` agent ([../../../../agents/build-fixer.md](../../../../agents/build-fixer.md), relative to this file). Read that section for the meaning; do not apply its fixes from this method.
