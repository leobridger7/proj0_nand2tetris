import argparse

from codewriter import *
from parser import *

from pathlib import Path


def main():
    argumentParser = argparse.ArgumentParser()
    argumentParser.add_argument("vmProgPath")
    
    vmProgPath = Path(argumentParser.parse_args().vmProgPath)

    vmFiles = []

    if vmProgPath.is_file():
        vmFiles.append(vmProgPath)
        outputAsmPath = Path(vmProgPath.parent) / (vmProgPath.stem + ".asm")
        outputDebugPath = Path(vmProgPath.parent) / (vmProgPath.stem + "Debug.txt")
    elif vmProgPath.is_dir():
        vmFiles = sorted(vmProgPath.rglob("*.vm"))
        outputAsmPath = vmProgPath / (vmProgPath.resolve().name + ".asm")
        outputDebugPath = vmProgPath / (vmProgPath.resolve().name + "Debug.txt")
    else:
        raise ValueError("un-recognised vm prog")

    codeWriter = CodeWriter(outputAsmPath)

    with (
        open(outputDebugPath, "w", encoding="utf-8") as debug
    ):
        if any(
            line.split("//")[0].strip().startswith("function Sys.init")
            for file_path in vm_files
            for line in file_path.read_text(encoding="utf-8").splitlines()
        ):
            # If Sys.init present, assume bootstrap code needed (if not assumed set up in test script)
            codeWriter.writeInit()

        for file in vmFiles:

            parser = Parser(file)
            codeWriter.setFileName(file.stem)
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
                    case CommandType.C_FUNCTION:
                        codeWriter.writeFunction(parser.arg1(), parser.arg2())
                    case CommandType.C_RETURN:
                        codeWriter.writeReturn()
                    case CommandType.C_CALL:
                        codeWriter.writeCall(parser.arg1(), parser.arg2())

    codeWriter.close()


if __name__ == '__main__':
    main()
