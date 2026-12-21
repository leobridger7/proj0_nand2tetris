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
            
            if parser.commandType() == CommandType.C_ARITHMETIC:
                codeWriter.writeArithmetic(parser.arg1())
            if parser.commandType() == CommandType.C_PUSH or parser.commandType() == CommandType.C_POP :
                codeWriter.writePushPop(parser.commandType(), parser.arg1(), parser.arg2())

    codeWriter.close()


if __name__ == '__main__':
    main()
