# Generated from TaskScript.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .TaskScriptParser import TaskScriptParser
else:
    from TaskScriptParser import TaskScriptParser

# This class defines a complete generic visitor for a parse tree produced by TaskScriptParser.

class TaskScriptVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by TaskScriptParser#program.
    def visitProgram(self, ctx:TaskScriptParser.ProgramContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#statement.
    def visitStatement(self, ctx:TaskScriptParser.StatementContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#addStmt.
    def visitAddStmt(self, ctx:TaskScriptParser.AddStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#updateStmt.
    def visitUpdateStmt(self, ctx:TaskScriptParser.UpdateStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#stateStmt.
    def visitStateStmt(self, ctx:TaskScriptParser.StateStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#oneTarget.
    def visitOneTarget(self, ctx:TaskScriptParser.OneTargetContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#manyTargets.
    def visitManyTargets(self, ctx:TaskScriptParser.ManyTargetsContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#dependStmt.
    def visitDependStmt(self, ctx:TaskScriptParser.DependStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#listStmt.
    def visitListStmt(self, ctx:TaskScriptParser.ListStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#printStmt.
    def visitPrintStmt(self, ctx:TaskScriptParser.PrintStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#letStmt.
    def visitLetStmt(self, ctx:TaskScriptParser.LetStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#ifStmt.
    def visitIfStmt(self, ctx:TaskScriptParser.IfStmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#projectBlock.
    def visitProjectBlock(self, ctx:TaskScriptParser.ProjectBlockContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#block.
    def visitBlock(self, ctx:TaskScriptParser.BlockContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#priorityAttr.
    def visitPriorityAttr(self, ctx:TaskScriptParser.PriorityAttrContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#dueAttr.
    def visitDueAttr(self, ctx:TaskScriptParser.DueAttrContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#tagsAttr.
    def visitTagsAttr(self, ctx:TaskScriptParser.TagsAttrContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#priorityLevel.
    def visitPriorityLevel(self, ctx:TaskScriptParser.PriorityLevelContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#dateValue.
    def visitDateValue(self, ctx:TaskScriptParser.DateValueContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#tag.
    def visitTag(self, ctx:TaskScriptParser.TagContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#sortKey.
    def visitSortKey(self, ctx:TaskScriptParser.SortKeyContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#blockedCond.
    def visitBlockedCond(self, ctx:TaskScriptParser.BlockedCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#titleCond.
    def visitTitleCond(self, ctx:TaskScriptParser.TitleCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#dueCond.
    def visitDueCond(self, ctx:TaskScriptParser.DueCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#orCond.
    def visitOrCond(self, ctx:TaskScriptParser.OrCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#tagCond.
    def visitTagCond(self, ctx:TaskScriptParser.TagCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#projectCond.
    def visitProjectCond(self, ctx:TaskScriptParser.ProjectCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#doneCond.
    def visitDoneCond(self, ctx:TaskScriptParser.DoneCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#andCond.
    def visitAndCond(self, ctx:TaskScriptParser.AndCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#parenCond.
    def visitParenCond(self, ctx:TaskScriptParser.ParenCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#overdueCond.
    def visitOverdueCond(self, ctx:TaskScriptParser.OverdueCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#priorityCond.
    def visitPriorityCond(self, ctx:TaskScriptParser.PriorityCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#notCond.
    def visitNotCond(self, ctx:TaskScriptParser.NotCondContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#comparisonExpr.
    def visitComparisonExpr(self, ctx:TaskScriptParser.ComparisonExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#countValue.
    def visitCountValue(self, ctx:TaskScriptParser.CountValueContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#literalValue.
    def visitLiteralValue(self, ctx:TaskScriptParser.LiteralValueContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#variableValue.
    def visitVariableValue(self, ctx:TaskScriptParser.VariableValueContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#literal.
    def visitLiteral(self, ctx:TaskScriptParser.LiteralContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by TaskScriptParser#compOp.
    def visitCompOp(self, ctx:TaskScriptParser.CompOpContext):
        return self.visitChildren(ctx)



del TaskScriptParser