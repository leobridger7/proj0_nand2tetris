from enum import Enum


class CommandType(Enum):

    C_ARITHMETIC = 1
    C_PUSH = 2
    C_POP = 3
    C_LABEL = 4
    C_GOTO = 5
    C_IF = 6
    C_FUNCTION = 7
    C_RETURN = 8
    C_CALL = 9

class Parser:

    def __init__(self, filePath):
        lines = []
        with open(filePath, "r") as file:
            lines = file.readlines()

        def extractCommandFromLine(line):
                line = line.split("//")[0].strip()
                return line if line else None

        self.commands = [command for line in lines if (command := extractCommandFromLine(line)) is not None]
        self.currentCommandIndex = -1

    def hasMoreCommands(self):
        if(self.currentCommandIndex < len(self.commands) - 1):
            return True
        else:
            return False

    def advance(self):
        self.currentCommandIndex += 1

    def commandType(self):
        commandStr = self.commands[self.currentCommandIndex].split()[0]
        commandType = None
        match commandStr:
            case "push":
                commandType = CommandType.C_PUSH
            case "pop":
                commandType = CommandType.C_POP
            case "label":
                commandType = CommandType.C_LABEL
            case "goto":
                commandType = CommandType.C_GOTO
            case "if-goto":
                commandType = CommandType.C_IF
            case "function":
                commandType = CommandType.C_FUNCTION
            case "return":
                commandType = CommandType.C_RETURN
            case "call":
                commandType = CommandType.C_CALL
            case _:
                # assume arithmetic TODO: double check this
                commandType = CommandType.C_ARITHMETIC

        return commandType


    def arg1(self):
        if self.commandType() == CommandType.C_ARITHMETIC:
            return self.commands[self.currentCommandIndex].split()[0]
        elif len(self.commands[self.currentCommandIndex].split()) >= 2:
            return self.commands[self.currentCommandIndex].split()[1]
        else:
            return "None"

    def arg2(self):
        if len(self.commands[self.currentCommandIndex].split()) >= 3:
            return self.commands[self.currentCommandIndex].split()[2]
        else:
            return "None"

    def getCurrentCommand(self):
        return self.commands[self.currentCommandIndex]
