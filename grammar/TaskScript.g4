grammar TaskScript;

// ---------------------------------------------------------------- parser rules

program      : statement* EOF ;

statement    : addStmt
             | updateStmt
             | stateStmt
             | dependStmt
             | listStmt
             | printStmt
             | letStmt
             | ifStmt
             | projectBlock
             ;

addStmt      : ADD TASK STRING attribute* SEMI ;
updateStmt   : UPDATE STRING attribute+ SEMI ;
stateStmt    : action=(COMPLETE | REOPEN | REMOVE) target SEMI ;
target       : STRING                      # oneTarget
             | ALL WHERE condition         # manyTargets
             ;
dependStmt   : DEPEND STRING ON STRING SEMI ;
listStmt     : LIST (WHERE condition)? (SORT BY sortKey)? SEMI ;
printStmt    : PRINT value (PLUS value)* SEMI ;
letStmt      : LET IDENT ASSIGN literal SEMI ;
ifStmt       : IF comparisonExpr block (ELSE block)? ;
projectBlock : PROJECT STRING block ;
block        : LBRACE statement* RBRACE ;

attribute    : PRIORITY priorityLevel      # priorityAttr
             | DUE dateValue               # dueAttr
             | TAGS LBRACK tag (COMMA tag)* RBRACK   # tagsAttr
             ;
priorityLevel : LOW | MEDIUM | HIGH | URGENT ;
dateValue    : DATE | IDENT ;
tag          : IDENT | STRING ;
sortKey      : PRIORITY | DUE | TITLE ;

// Operator precedence (highest first): not, and, or
condition    : NOT condition                       # notCond
             | condition AND condition             # andCond
             | condition OR condition              # orCond
             | LPAREN condition RPAREN             # parenCond
             | DONE                                # doneCond
             | OVERDUE                             # overdueCond
             | BLOCKED                             # blockedCond
             | PRIORITY compOp (priorityLevel | IDENT)   # priorityCond
             | DUE compOp dateValue                # dueCond
             | TAG HAS tag                         # tagCond
             | TITLE CONTAINS STRING               # titleCond
             | PROJECT ASSIGN STRING               # projectCond
             ;

comparisonExpr : value compOp value ;
value        : COUNT (LPAREN condition RPAREN)?    # countValue
             | literal                             # literalValue
             | IDENT                               # variableValue
             ;
literal      : STRING | NUMBER | DATE | priorityLevel ;
compOp       : ASSIGN | NEQ | LT | LE | GT | GE ;

// ----------------------------------------------------------------- lexer rules

ADD : 'add' ;           TASK : 'task' ;         UPDATE : 'update' ;
COMPLETE : 'complete' ; REOPEN : 'reopen' ;     REMOVE : 'remove' ;
ALL : 'all' ;           WHERE : 'where' ;       DEPEND : 'depend' ;
ON : 'on' ;             LIST : 'list' ;         SORT : 'sort' ;
BY : 'by' ;             PRINT : 'print' ;       LET : 'let' ;
IF : 'if' ;             ELSE : 'else' ;         PROJECT : 'project' ;
PRIORITY : 'priority' ; DUE : 'due' ;           TAGS : 'tags' ;
TAG : 'tag' ;           HAS : 'has' ;           TITLE : 'title' ;
CONTAINS : 'contains' ; LOW : 'low' ;           MEDIUM : 'medium' ;
HIGH : 'high' ;         URGENT : 'urgent' ;     NOT : 'not' ;
AND : 'and' ;           OR : 'or' ;             DONE : 'done' ;
OVERDUE : 'overdue' ;   BLOCKED : 'blocked' ;   COUNT : 'count' ;

NEQ : '!=' ;   LE : '<=' ;   GE : '>=' ;   LT : '<' ;   GT : '>' ;
ASSIGN : '=' ; PLUS : '+' ;  SEMI : ';' ;  COMMA : ',' ;
LBRACE : '{' ; RBRACE : '}' ; LBRACK : '[' ; RBRACK : ']' ;
LPAREN : '(' ; RPAREN : ')' ;

DATE   : [0-9] [0-9] [0-9] [0-9] '-' [0-9] [0-9] '-' [0-9] [0-9] ;
NUMBER : [0-9]+ ;
IDENT  : [a-zA-Z_] [a-zA-Z0-9_]* ;
STRING : '"' ( '\\' ["\\] | ~["\\\r\n] )* '"' ;

COMMENT : '#' ~[\r\n]* -> skip ;
WS      : [ \t\r\n]+ -> skip ;

// Catch-all tokens so lexical mistakes get a clear message instead of being dropped.
UNTERMINATED_STRING : '"' ( '\\' ["\\] | ~["\\\r\n] )* ;
UNKNOWN_CHAR        : . ;
