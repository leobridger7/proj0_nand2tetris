from dataclasses import dataclass
from enum import auto, Enum


class TokenType(Enum):
    KEYWORD = "keyword"
    SYMBOL = "symbol"
    IDENTIFIER = "identifier"
    INT_CONST = "integerConstant"
    STRING_CONST = "stringConstant"

class KeyWord(Enum):
    CLASS = "class"
    METHOD = "method"
    FUNCTION = "function"
    CONSTRUCTOR = "constructor"
    INT = "int"
    BOOLEAN = "boolean"
    CHAR = "char"
    VOID = "void"
    VAR = "var"
    STATIC = "static"
    FIELD = "field"
    LET = "let"
    DO = "do"
    IF = "if"
    ELSE = "else"
    WHILE = "while"
    RETURN = "return"
    TRUE = "true"
    FALSE = "false"
    NULL = "null"
    THIS = "this"

KEYWORD_STRINGS = [kw.value for kw in KeyWord]

SYMBOLS = [
    '{',
    '}',
    '(',
    ')',
    '[',
    ']',
    '.',
    ',',
    ';',
    '+',
    '-',
    '*',
    '/',
    '&',
    '|',
    '<',
    '>',
    '=',
    '~'
]

NON_SLASH_SYMBOLS = set(SYMBOLS) - {'/'}

class State(Enum):
    START = auto()
    WORD = auto()
    INT = auto()
    NON_SLASH_SYMBOL = auto()
    STRING_CONSTANT = auto()
    FORWARD_SLASH = auto()
    END_OF_LINE_COMMENT = auto()
    BLOCK_COMMENT = auto()
    BLOCK_COMMENT_END = auto()

@dataclass(frozen=True)
class TransitionEvents:
    nextState: State
    emit: bool
    swallowChar: bool
    clearBuff: bool = False

STATE_TRANSITION_TABLE = {
    State.START: {
        (lambda nextChar: (nextChar.isascii() and nextChar.isalpha()) or nextChar == "_"): TransitionEvents(State.WORD, False, False),
        (lambda nextChar: (nextChar.isascii() and nextChar.isdigit())): TransitionEvents(State.INT, False, False),
        (lambda nextChar: (nextChar in NON_SLASH_SYMBOLS)): TransitionEvents(State.NON_SLASH_SYMBOL, False, False),
        (lambda nextChar: nextChar  == "\""): TransitionEvents(State.STRING_CONSTANT, False, True),
        (lambda nextChar: nextChar  == "/"): TransitionEvents(State.FORWARD_SLASH, False, False),
        (lambda nextChar: True): TransitionEvents(State.START, False, True),
    },
    State.WORD: {
        (lambda nextChar: (nextChar.isascii() and nextChar.isalpha()) or nextChar == "_"): TransitionEvents(State.WORD, False, False),
        (lambda nextChar: (nextChar.isascii() and nextChar.isdigit())): TransitionEvents(State.WORD, False, False),
        (lambda nextChar: (nextChar in NON_SLASH_SYMBOLS)): TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        (lambda nextChar: nextChar  == "\""): TransitionEvents(State.STRING_CONSTANT, True, True),
        (lambda nextChar: nextChar  == "/"): TransitionEvents(State.FORWARD_SLASH, True, False),
        (lambda nextChar: True): TransitionEvents(State.START, True, True),
    },
    State.INT: {
        (lambda nextChar: (nextChar.isascii() and nextChar.isalpha()) or nextChar == "_"): TransitionEvents(State.WORD, True, False),
        (lambda nextChar: (nextChar.isascii() and nextChar.isdigit())): TransitionEvents(State.INT, False, False),
        (lambda nextChar: (nextChar in NON_SLASH_SYMBOLS)): TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        (lambda nextChar: nextChar  == "\""): TransitionEvents(State.STRING_CONSTANT, True, True),
        (lambda nextChar: nextChar  == "/"): TransitionEvents(State.FORWARD_SLASH, True, False),
        (lambda nextChar: True): TransitionEvents(State.START, True, True),
    },
    State.NON_SLASH_SYMBOL: {
        (lambda nextChar: (nextChar.isascii() and nextChar.isalpha()) or nextChar == "_"): TransitionEvents(State.WORD, True, False),
        (lambda nextChar: (nextChar.isascii() and nextChar.isdigit())): TransitionEvents(State.INT, True, False),
        (lambda nextChar: (nextChar in NON_SLASH_SYMBOLS)): TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        (lambda nextChar: nextChar  == "\""): TransitionEvents(State.STRING_CONSTANT, True, True),
        (lambda nextChar: nextChar  == "/"): TransitionEvents(State.FORWARD_SLASH, True, False),
        (lambda nextChar: True): TransitionEvents(State.START, True, True),
    },
    State.STRING_CONSTANT: {
        (lambda nextChar: nextChar  == "\""): TransitionEvents(State.START, True, True),
        (lambda nextChar: True): TransitionEvents(State.STRING_CONSTANT, False, False),
    },
    State.FORWARD_SLASH: {
        (lambda nextChar: (nextChar.isascii() and nextChar.isalpha()) or nextChar == "_"): TransitionEvents(State.WORD, True, False),
        (lambda nextChar: (nextChar.isascii() and nextChar.isdigit())): TransitionEvents(State.INT, True, False),
        (lambda nextChar: nextChar in set(NON_SLASH_SYMBOLS) - {'*'}): TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        (lambda nextChar: nextChar  == "\""): TransitionEvents(State.STRING_CONSTANT, True, True),
        (lambda nextChar: nextChar  == "/"): TransitionEvents(State.END_OF_LINE_COMMENT, False, True, clearBuff=True),
        (lambda nextChar: nextChar  == "*"): TransitionEvents(State.BLOCK_COMMENT, False, True, clearBuff=True),
        (lambda nextChar: True): TransitionEvents(State.START, True, True),
    },
    State.END_OF_LINE_COMMENT: {
        (lambda nextChar: nextChar == "\n"): TransitionEvents(State.START, False, True),
        (lambda nextChar: True): TransitionEvents(State.END_OF_LINE_COMMENT, False, True),
    },
    State.BLOCK_COMMENT: {
        (lambda nextChar: nextChar  == "*"): TransitionEvents(State.BLOCK_COMMENT_END, False, True),
        (lambda nextChar: True): TransitionEvents(State.BLOCK_COMMENT, False, True),
    },
    State.BLOCK_COMMENT_END: {
        (lambda nextChar: nextChar  == "/"): TransitionEvents(State.START, False, True),
        (lambda nextChar: nextChar  == "*"): TransitionEvents(State.BLOCK_COMMENT_END, False, True),
        (lambda nextChar: True): TransitionEvents(State.BLOCK_COMMENT, False, True),
    },
}

class JackTokeniser:

    def __init__(self, filePath):

        self.tokens = []
        self.tokenIndex = -1

        self._tokenize(filePath.read_text(encoding="utf-8"))
        
    
    def _tokenize(self, inputStr):

        inputStr += " "  # adding a space to trigger buffer flush at the end
        charIndex = 0
        
        state = State.START
        buff = ""

        def emitBuff(state):
            nonlocal buff
            match state:
                case State.WORD:
                    self.tokens.append((buff, TokenType.KEYWORD if buff in KEYWORD_STRINGS else TokenType.IDENTIFIER))
                case State.INT:
                    self.tokens.append((buff, TokenType.INT_CONST))
                case State.NON_SLASH_SYMBOL:
                    self.tokens.append((buff, TokenType.SYMBOL))
                case State.STRING_CONSTANT:
                    self.tokens.append((buff, TokenType.STRING_CONST))
                case State.FORWARD_SLASH:
                    self.tokens.append((buff, TokenType.SYMBOL))
                case _:
                    raise ValueError(f"Emit function not defined for state {state.value}")
            buff = ""
        
        while charIndex < len(inputStr):

            nextChar = inputStr[charIndex]

            transition = None
            for key, val in STATE_TRANSITION_TABLE[state].items():
                if key(nextChar):
                    transition = val
                    break

            if transition is None:
                raise ValueError("Transition not found in transition table")

            if transition.emit:
                emitBuff(state)
            
            if not transition.swallowChar:
                buff += nextChar

            if transition.clearBuff:
                buff = ""

            state = transition.nextState

            charIndex += 1

    def hasMoreTokens(self):
        return self.tokenIndex < len(self.tokens) - 1

    def advance(self):
        self.tokenIndex += 1

    def tokenType(self):
        return self.tokens[self.tokenIndex][1]

    def keyword(self):
        return self.tokens[self.tokenIndex][0]

    def symbol(self):
        return self.tokens[self.tokenIndex][0]

    def identifier(self):
        return self.tokens[self.tokenIndex][0]

    def intVal(self):
        return int(self.tokens[self.tokenIndex][0])

    def stringVal(self):
        return self.tokens[self.tokenIndex][0]


    # # OLD STATEMACHINE APPROACH (defining entry and exit functions for each state):
    # def _tokenize():
    #     while nextChar != "":

    #         nextState = STATE_TO_FUNCTIONS[currState].process(ctx, nextChar)

    #         if nextState != currState:
    #             STATE_TO_FUNCTIONS[currState].onExit(ctx)
    #             STATE_TO_FUNCTIONS[nextState].onEntry(ctx)
    #             currState = nextState

    #         nextChar = f.read(1)

    #     # flush the final token at EOF using a space sentinel
    #     nextState = STATE_TO_FUNCTIONS[currState].process(ctx, " ")
    #     if nextState != currState:
    #         STATE_TO_FUNCTIONS[currState].onExit(ctx)


    # # OLD CASE STATEMENT APPROACH:
    # def _tokenize():

    #     state = State.START
    #     buff = ""

    #     nextChar = file.read(1)

    #     while nextChar != "":

    #         reprocess = False

    #         match state:
    #             case State.START:
    #                 if (nextChar.isascii() and nextChar.isalpha()) or nextChar == "_":
    #                     buff += nextChar
    #                     state = State.WORD
    #                 elif nextChar.isascii() and nextChar.isdigit():
    #                     buff += nextChar
    #                     state = State.INT
    #                 elif nextChar in NON_SLASH_SYMBOLS:
    #                     buff += nextChar
    #                     state = State.SYMBOL
    #                 elif nextChar == "\"":
    #                     buff = ""
    #                     state = State.STRING_CONSTANT
    #                 elif nextChar == "/":
    #                     buff += nextChar
    #                     state = State.FORWARD_SLASH
    #                 else:
    #                     state = State.START

    #             case State.WORD:
    #                 if not (nextChar.isalnum() or nextChar == "_"):
    #                     if buff in KEYWORD_STRINGS:
    #                         self.tokens.append((buff, TokenType.KEYWORD))
    #                     else:
    #                         self.tokens.append((buff, TokenType.IDENTIFIER))
    #                     buff = ""
    #                     reprocess = True
    #                     state = State.START
    #                 else:
    #                     buff += nextChar

    #             case State.INT:
    #                 if not nextChar.isdigit():
    #                     self.tokens.append((buff, TokenType.INT_CONST))
    #                     buff = ""
    #                     reprocess = True
    #                     state = State.START
    #                 else:
    #                     buff += nextChar

    #             case State.SYMBOL:
    #                 self.tokens.append((buff, TokenType.SYMBOL))
    #                 buff = ""
    #                 reprocess = True
    #                 state = State.START

    #             case State.STRING_CONSTANT:
    #                 if nextChar == "\"":
    #                     self.tokens.append((buff, TokenType.STRING_CONSTANT))
    #                     buff = ""
    #                     state = State.START
    #                 else:
    #                     buff += nextChar

    #             case State.FORWARD_SLASH:
    #                 if nextChar == "/":
    #                     buff = ""
    #                     state = State.END_OF_LINE_COMMENT
    #                 elif nextChar == "*":
    #                     buff = ""
    #                     state = State.BLOCK_COMMENT
    #                 else:
    #                     state = State.SYMBOL
    #                     reprocess = True

    #             case State.END_OF_LINE_COMMENT:
    #                 if nextChar == "\n":
    #                     state = State.START
                    
    #             case State.BLOCK_COMMENT:
    #                 if nextChar == "*":
    #                     state = State.BLOCK_COMMENT_END

    #             case State.BLOCK_COMMENT_END:
    #                 if nextChar == "/":
    #                     state = State.START
    #                 elif nextChar == "*":
    #                     state = State.BLOCK_COMMENT_END
    #                 else:
    #                     state = State.BLOCK_COMMENT

    #         if not reprocess:
    #             nextChar = file.read(1)
        
    #     # flush
    #     if buff != "":
    #         match state:
    #             case State.SYMBOL | State.FORWARD_SLASH:
    #                 self.tokens.append((buff, TokenType.SYMBOL))
    #             case State.WORD:
    #                 token_type = TokenType.KEYWORD if buff in KEYWORD_STRINGS else TokenType.IDENTIFIER
    #                 self.tokens.append((buff, token_type))
    #             case State.INT:
    #                 self.tokens.append((buff, TokenType.INT_CONST))
