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

KEYWORD_STRINGS = {kw.value for kw in KeyWord}

SYMBOLS = {'{', '}', '(', ')', '[', ']', '.', ',', ';', '+', '-', '*', '/', '&', '|', '<', '>', '=', '~'}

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

NON_SLASH_SYMBOLS = SYMBOLS - {'/'}
NON_SLASH_OR_STAR_SYMBOLS = NON_SLASH_SYMBOLS - {'*'}

def _is_word_start(c): return (c.isascii() and c.isalpha()) or c == "_"
def _is_digit(c): return c.isascii() and c.isdigit()
def _is_non_slash_sym(c): return c in NON_SLASH_SYMBOLS
def _is_non_slash_or_star_sym(c): return c in NON_SLASH_OR_STAR_SYMBOLS
def _is_quote(c): return c == '"'
def _is_slash(c): return c == "/"
def _is_star(c): return c == "*"
def _is_newline(c): return c == "\n"
def _is_any(c): return True

STATE_TRANSITION_TABLE = {
    State.START: {
        _is_word_start: TransitionEvents(State.WORD, False, False),
        _is_digit: TransitionEvents(State.INT, False, False),
        _is_non_slash_sym: TransitionEvents(State.NON_SLASH_SYMBOL, False, False),
        _is_quote: TransitionEvents(State.STRING_CONSTANT, False, True),
        _is_slash: TransitionEvents(State.FORWARD_SLASH, False, False),
        _is_any: TransitionEvents(State.START, False, True),
    },
    State.WORD: {
        _is_word_start: TransitionEvents(State.WORD, False, False),
        _is_digit: TransitionEvents(State.WORD, False, False),
        _is_non_slash_sym: TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        _is_quote: TransitionEvents(State.STRING_CONSTANT, True, True),
        _is_slash: TransitionEvents(State.FORWARD_SLASH, True, False),
        _is_any: TransitionEvents(State.START, True, True),
    },
    State.INT: {
        _is_word_start: TransitionEvents(State.WORD, True, False),
        _is_digit: TransitionEvents(State.INT, False, False),
        _is_non_slash_sym: TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        _is_quote: TransitionEvents(State.STRING_CONSTANT, True, True),
        _is_slash: TransitionEvents(State.FORWARD_SLASH, True, False),
        _is_any: TransitionEvents(State.START, True, True),
    },
    State.NON_SLASH_SYMBOL: {
        _is_word_start: TransitionEvents(State.WORD, True, False),
        _is_digit: TransitionEvents(State.INT, True, False),
        _is_non_slash_sym: TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        _is_quote: TransitionEvents(State.STRING_CONSTANT, True, True),
        _is_slash: TransitionEvents(State.FORWARD_SLASH, True, False),
        _is_any: TransitionEvents(State.START, True, True),
    },
    State.STRING_CONSTANT: {
        _is_quote: TransitionEvents(State.START, True, True),
        _is_any: TransitionEvents(State.STRING_CONSTANT, False, False),
    },
    State.FORWARD_SLASH: {
        _is_word_start: TransitionEvents(State.WORD, True, False),
        _is_digit: TransitionEvents(State.INT, True, False),
        _is_non_slash_or_star_sym: TransitionEvents(State.NON_SLASH_SYMBOL, True, False),
        _is_quote: TransitionEvents(State.STRING_CONSTANT, True, True),
        _is_slash: TransitionEvents(State.END_OF_LINE_COMMENT, False, True, clearBuff=True),
        _is_star: TransitionEvents(State.BLOCK_COMMENT, False, True, clearBuff=True),
        _is_any: TransitionEvents(State.START, True, True),
    },
    State.END_OF_LINE_COMMENT: {
        _is_newline: TransitionEvents(State.START, False, True),
        _is_any: TransitionEvents(State.END_OF_LINE_COMMENT, False, True),
    },
    State.BLOCK_COMMENT: {
        _is_star: TransitionEvents(State.BLOCK_COMMENT_END, False, True),
        _is_any: TransitionEvents(State.BLOCK_COMMENT, False, True),
    },
    State.BLOCK_COMMENT_END: {
        _is_slash: TransitionEvents(State.START, False, True),
        _is_star: TransitionEvents(State.BLOCK_COMMENT_END, False, True),
        _is_any: TransitionEvents(State.BLOCK_COMMENT, False, True),
    },
}

class JackTokeniser:

    def __init__(self, filePath):

        self.tokens = []
        self.tokenIndex = -1

        self._tokenize(filePath.read_text(encoding="utf-8"))
    
    def _tokenize(self, inputStr):

        inputStr += " "  # adding a space to trigger buffer flush at the end
        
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

        for nextChar in inputStr:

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
