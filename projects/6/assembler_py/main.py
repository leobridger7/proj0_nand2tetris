import argparse
import re

from code import *
from parser import *
from symboltable import *

from pathlib import Path


def main():
    argumentParser = argparse.ArgumentParser()
    argumentParser.add_argument("assemblyFilePath")
    
    assemblyFilePath = Path(argumentParser.parse_args().assemblyFilePath)
    outputHackPath = Path(assemblyFilePath.parent) / (assemblyFilePath.stem + ".hack")
    outputDebugPath = Path(assemblyFilePath.parent) / (assemblyFilePath.stem + "Debug.txt")

    parser = Parser(str(assemblyFilePath))
    coder = CodeGenerator()
    symbolTable = SymbolTable()

    # Step 1: Add labels to symbolTable
    instructionAddr = 0
    while(parser.hasMoreCommands() == True):
        parser.advance()
        if (parser.commandType() == CommandType.L_COMMAND):
            symbol = parser.symbol()
            if symbol.isdigit():
                pass  # assuming hardcoded value, leave as it is
            elif not symbolTable.contains(symbol):
                symbolTable.addEntry(symbol, instructionAddr)
        else:
            # C or A command
            instructionAddr += 1

    parser.reset()

    # Step 2: Add variables to symbol table and generate machine code
    variable_symbol_addr_counter = 16
    with (
        open(outputHackPath, "w", encoding="utf-8") as hack,
        open(outputDebugPath, "w", encoding="utf-8") as debug
    ):
        while(parser.hasMoreCommands() == True):
            parser.advance()
            debug.write(" ".join([str(x) for x in [parser.getCurrentCommand(), parser.commandType(), parser.comp(), parser.dest(), parser.jump()]]) + "\n")
            if(parser.commandType() == CommandType.A_COMMAND):
                symbol = parser.symbol()
                if symbol.isdigit():
                    val = symbol
                else:
                    if symbolTable.contains(symbol):
                        val = symbolTable.getAddress(symbol)
                    else:
                        symbolTable.addEntry(symbol, variable_symbol_addr_counter)
                        val = variable_symbol_addr_counter
                        variable_symbol_addr_counter += 1
                hack.write("0" + f"{int(val):015b}" + "\n")
            elif(parser.commandType() == CommandType.C_COMMAND):
                hack.write("111" + coder.comp(parser.comp()) + coder.dest(parser.dest()) + coder.jump(parser.jump()) + "\n")
        
        debug.write("\n\nSymbol table:\n" + symbolTable.print())


if __name__ == '__main__':
    main()
