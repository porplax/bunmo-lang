import typing
from rich.console import Console
from rich.markup import escape
from . import panic, warnings

console = Console()


class ErrorStack:
    def __init__(self, program: str) -> None:
        self.program: str = program
        self.lines: typing.List[str] = self.program.splitlines()
        self._errors: typing.List[panic.PanicState] = []
        self._warnings: typing.List[warnings.WarningState] = []

    def _print_panic(self, e: panic.PanicState):
        console.print('[red]error occurred while compiling...[/red]')
        if (e.colno[0] == -1) and (e.colno[1] == -1):
            pass

        upperline = None
        if (e.lineno - 1) > 0 and (self.lines[e.lineno - 2] != ""):
            upperline = f"[d]({e.lineno - 1})[/d] | [d][i]\
{escape(self.lines[e.lineno - 2])}[/d][/i]"

        err = f"[b]{e.err.name.replace('_', ' ')}[/b]"
        console.print(err)
        line = (
            f"[d]({e.lineno})[/d] | [u]{escape(self.lines[e.lineno - 1])}[/u]"
        )
        msg = f"[yellow]{e.msg}[/yellow]"
        if upperline:
            console.print(upperline)
            console.print("     [d]...[/d]")
        console.print(line)
        console.print(f"{msg}")

    def critcal(self, s: panic.PanicState):
        self._print_panic(s)
        exit(1)

    def panic(self, s: panic.PanicState):
        self._errors.append(s)

    def warn(self, s: warnings.WarningState):
        self._warnings.append(s)

    def unwind(self):
        if self._warnings:
            for w in self._warnings:
                pass

        if self._errors:
            for e in self._errors:
                self._print_panic(e)
            exit(1)


__all__ = ["ErrorStack"]
