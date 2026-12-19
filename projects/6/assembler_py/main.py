import argparse
import re

from enum import Enum
from pathlib import Path


class CommandType(Enum):
    A_COMMAND = 1
    C_COMMAND = 2
    L_COMMAND = 3


class Parser:

    commands = None
    currentCommandIndex = -1

    def __init__(self, filePath):
        """"""
        lines = []
        with open(filePath, "r") as file:
            lines = file.readlines()

        def extractCommandFromLine(line):
                line = line.split("//")[0].strip()
                return line if line else None

        self.commands = [command for line in lines if (command := extractCommandFromLine(line)) is not None]

    def reset(self):
        """"""
        self.currentCommandIndex = -1

    def hasMoreCommands(self):
        """"""
        if(self.currentCommandIndex < len(self.commands) - 1):
            return True
        else:
            return False

    def advance(self):
        """"""
        self.currentCommandIndex += 1

    def commandType(self):
        """"""
        if self.commands[self.currentCommandIndex][0] == '@':
            return CommandType.A_COMMAND
        elif self.commands[self.currentCommandIndex][0] == '(':
            return CommandType.L_COMMAND
        else:
            return CommandType.C_COMMAND

    def symbol(self):
        """"""
        if self.commands[self.currentCommandIndex][0] == '@':
            return self.commands[self.currentCommandIndex][1:]
        else:
            match = re.search(r"\((.+)\)", self.commands[self.currentCommandIndex])
            return match.group(1)

    def _splitCCommand(self):
        """"""
        comp = None
        dest = None
        jump = None
        destSplit = self.commands[self.currentCommandIndex].split('=')
        if(len(destSplit) > 1):
            dest = destSplit[0]
            remainder = destSplit[1]
        else:
            dest = None
            remainder = destSplit[0]           
        jumpSplit = remainder.split(';')
        comp = jumpSplit[0]
        if(len(jumpSplit) > 1):
            jump = jumpSplit[1]
        else:
            jump = None           

        return (comp, dest, jump)

    def comp(self):
        """"""
        return self._splitCCommand()[0]

    def dest(self):
        """"""
        return self._splitCCommand()[1]

    def jump(self):
        """"""
        return self._splitCCommand()[2]

    def getCurrentCommand(self):
        return self.commands[self.currentCommandIndex]

class CodeGenerator:

    def __init__(self):
        pass

    def comp(self, comp):
        """"""
        lookup = {
            "0": "0101010",
            "1": "0111111",
            "-1": "0111010",
            "D": "0001100",
            "A": "0110000",
            "!D": "0001101",
            "!A": "0110001",
            "-D": "0001111",
            "-A": "0110011",
            "D+1": "0011111",
            "A+1": "0110111",
            "D-1": "0001110",
            "A-1": "0110010",
            "D+A": "0000010",
            "D-A": "0010011",
            "A-D": "0000111",
            "D&A": "0000000",
            "D|A": "0010101",
            "M": "1110000",
            "!M": "1110001",
            "-M": "1110011",
            "M+1": "1110111",
            "M-1": "1110010",
            "D+M": "1000010",
            "D-M": "1010011",
            "M-D": "1000111",
            "D&M": "1000000",
            "D|M": "1010101"
        }
        return lookup[comp]

    def dest(self, dest):
        """"""
        lookup = {
            None: "000",
            "M": "001",
            "D": "010",
            "MD": "011",
            "A": "100",
            "AM": "101",
            "AD": "110",
            "AMD": "111"
        }
        return lookup[dest]

    def jump(self, jump):
        """"""
        lookup = {
            None: "000",
            "JGT": "001",
            "JEQ": "010",
            "JGE": "011",
            "JLT": "100",
            "JNE": "101",
            "JLE": "110",
            "JMP": "111"
        }
        return lookup[jump]

class SymbolTable:

    def __init__(self):
        """"""
        self.table = {
            "SP": 0,
            "LCL": 1,
            "ARG": 2,
            "THIS": 3,
            "THAT": 4,
            "SCREEN": 16384,
            "KBD": 24576
        }
        for i in range(16):
            self.table["R"+str(i)] = i

    def addEntry(self, symbol, address):
        """"""
        self.table[symbol] = address

    def contains(self, symbol):
        """"""
        return symbol in self.table
            
    def getAddress(self, symbol):
        """"""
        return self.table[symbol]

    def print(self):
        """"""
        return "\n".join(f"{k}: {v}" for k, v in self.table.items())


def main():
    argumentParser = argparse.ArgumentParser()
    argumentParser.add_argument("assemblyFilePath")
    assemblyFilePath = argumentParser.parse_args().assemblyFilePath
    
    p = Path(assemblyFilePath)
    outputHackPath = Path(p.parent) / (p.stem + ".hack")
    outputDebugPath = Path(p.parent) / (p.stem + "Debug.txt")

    parser = Parser(assemblyFilePath)
    coder = CodeGenerator()
    symbolTable = SymbolTable()

    intstruction_addr_counter = 0
    while(parser.hasMoreCommands() == True):
        parser.advance()
        if (parser.commandType() == CommandType.A_COMMAND or parser.commandType() == CommandType.C_COMMAND):
            intstruction_addr_counter += 1
        elif (parser.commandType() == CommandType.L_COMMAND):
            symbol = parser.symbol()
            if symbol[0] == 0 or symbol[0] == 1:
                pass
            elif not symbolTable.contains(symbol):
                symbolTable.addEntry(symbol, intstruction_addr_counter)

    parser.reset()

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
