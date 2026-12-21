import argparse

from codewriter import *
from parser import *

from pathlib import Path


def main():
    argumentParser = argparse.ArgumentParser()
    argumentParser.add_argument("vmFilePath")
    
    vmFilePath = Path(argumentParser.parse_args().vmFilePath)
    outputAsmPath = Path(vmFilePath.parent) / (vmFilePath.stem + ".asm")
    outputDebugPath = Path(vmFilePath.parent) / (vmFilePath.stem + "Debug.txt")

    parser = Parser(vmFilePath)
    codeWriter = CodeWriter(outputAsmPath)

    with (
        open(outputDebugPath, "w", encoding="utf-8") as debug
    ):
        while(parser.hasMoreCommands() == True):
            parser.advance()
            debug.write(" ".join([str(x) for x in [parser.getCurrentCommand(), parser.commandType(), parser.arg1(), parser.arg2()]]) + "\n")
            
            commandType = parser.commandType()
            match commandType:
                case CommandType.C_ARITHMETIC:
                    codeWriter.writeArithmetic(parser.arg1())
                case CommandType.C_PUSH | CommandType.C_POP :
                    codeWriter.writePushPop(parser.commandType(), parser.arg1(), parser.arg2())
                case CommandType.C_LABEL:
                    codeWriter.writeLabel(parser.arg1())
                case CommandType.C_GOTO:
                    codeWriter.writeGoto(parser.arg1())
                case CommandType.C_IF:
                    codeWriter.writeIf(parser.arg1())

    codeWriter.close()


if __name__ == '__main__':
    main()
