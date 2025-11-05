import bunmo
import sys
from pathlib import Path


def main():
    arguments = sys.argv[1:]
    file_path = Path(arguments[0])
    program = open(file_path, "r").read()
    reporter = bunmo.reporter.stack.ErrorStack(program)
    
    tokens = bunmo.scanner.lex.lex_program(program, reporter)
    ast = bunmo.syntax.parser.RecursiveDescentParser(tokens, reporter)()
    hir, symtable = bunmo.semantic.analysis.HIRTransformer(reporter)(ast)
    reporter.unwind()
    
    gen = bunmo.ir.generator.IRGenerator(symtable, file_path.stem)
    module = gen(hir)
    
    print(str(module))


if __name__ == "__main__":
    main()
