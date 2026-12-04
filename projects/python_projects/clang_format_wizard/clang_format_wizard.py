# -*- coding: utf-8 -*-
"""
clang_format_wizard.py
معالج .clang-format لـ C++ (من غير BasedOnStyle).

- أسئلة عامة (مجموعات) بدل مئات الأسئلة: كل مجموعة ليها اختيارات جاهزة،
  وبعدها بيسألك: "فيه فرق بين الحاجات دي؟" لو آه بتدخل وتعدّل الـ options واحد واحد.
- المعاينة قبل/بعد بتتعمل بتشغيل clang-format الحقيقي عندك، والجزء المتغيّر متلوّن.
- أي option أو قيمة مش مدعومة في إصدارك بتتخطّى/بتتقفل لوحدها.
- اللي مش بتسأل عنه = قيمة LLVM، ومكتوب صراحةً في الملف النهائي.

التشغيل:   python clang_format_wizard.py
"""
import difflib
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from concurrent.futures import ThreadPoolExecutor

CF = shutil.which("clang-format") or "clang-format"
B = "true|false"

# قرارات ثابتة (مش بتتسأل): مسافات بس، و 4 في كل الإزاحات
FIXED = {"UseTab": "Never", "IndentWidth": "4", "TabWidth": "4",
         "ContinuationIndentWidth": "4", "ConstructorInitializerIndentWidth": "4"}

# ----------------------------------------------------------------------------
# أمثلة الكود (قبل)
# ----------------------------------------------------------------------------
SAMPLES = {
    "basic": r"""#include <iostream>
namespace app {
class Widget : public Base {
public:
Widget(int a,int b):a_(a),b_(b){}
int sum() const { return a_+b_; }
private:
int a_;
int b_;
};
int main(){
if(true){
for(int i=0;i<3;++i){
std::cout<<i<<std::endl;
}
}
switch(x){case 1:foo();break;default:bar();}
}
}
""",
    "brace": r"""namespace n {
class C { int a; };
struct S { int b; };
union U { int c; float d; };
enum E { A };
extern "C" { void c(); }
void f() { if (a) { x(); } else { y(); } while (z) { w(); } try { t(); } catch (...) { c(); } do { q(); } while (a); switch (a) { case 1: { b(); } break; } }
void empty() {}
class Empty {};
}
""",
    "short": r"""enum Color { Red, Green };
int get() { return 1; }
void empty() {}
void sem() {};
void f(int x) {
if (x) return;
if (x) a(); else b();
while (x) --x;
for (;;) g();
{ foo(); }
switch (x) { case 1: return; case 2: break; }
auto l = [](int a) { return a; };
auto m = []() {};
}
""",
    "break": r"""int veryLongFunctionNameForTesting(int firstArgument, int secondArgument, int thirdArgument, int fourth) { return firstArgument + secondArgument * thirdArgument - fourth + firstArgument * secondArgument; }
class Derived : public BaseNumberOne, public BaseNumberTwo, public BaseNumberThree, public BaseNumberFour {};
Derived::Derived(int a, int b) : BaseNumberOne(a), BaseNumberTwo(b), member_one_(a), member_two_(b), member_three_(a + b) {}
bool r = condition_one_is_true && condition_two_is_true || condition_three_is_true && condition_four_is_true;
int t = isGood ? computeTheFirstValueWithLongName(argument) : computeTheSecondValueWithLongName(argument);
""",
    "call": r"""void g() {
result = someFunction(argumentNumberOne, argumentNumberTwo, argumentNumberThree, argumentNumberFour, five);
int total = firstVariable + secondVariable + thirdVariable + fourthVariable + fifthVariable + sixth;
}
void declaration(int firstParameterName, int secondParameterName, int thirdParameterName, int fourthParam);
""",
    "align": r"""int a = 1;
double longer_name = 2.0;
std::string s;
#define SHORT 1
#define LONGER_MACRO 22
struct S { int x : 3; int yy : 5; };
int z = 5; // trailing
int zzzzzz = 6; // another trailing
#define M(x) do { \
foo(x); \
bar(x); \
} while (0)
Point pts[] = {{1, 2}, {300, 4}, {5, 60}};
""",
    "ptr": r"""int* a; int *b; int & r = x; char * * pp; const int * p = nullptr; int const * const q = nullptr;
auto f(int*p, int&r) -> int*;
""",
    "spaces": r"""void f(int x) {
int a=1; int arr[3]={1,2,3}; std::vector<int> v{1,2,3}; std::vector<std::vector<int>> vv;
if(x){ for(auto e:v){ foo(e); } while(x){} switch(x){case 1:break;}}
auto c = (int)x; bool n = !x; foo( ); int y = arr [0];
x++; // comment
}
class A:public B{ A():B(){} };
struct F { unsigned a:1; unsigned b:2; };
template<class T> struct G{};
std::map<int, std::vector<int> > m;
""",
    "blank": r"""#include <a>



int f() {

return 1;

}
class A {
public:
int a;
private:
int b;
};
void g() {}
void h() {}
""",
    "incl": r"""#include "z.h"
#include <vector>
#include "a.h"
#include <algorithm>
#include <cstdio>
using std::vector; using std::string; using std::cout;
int main() {}
""",
    "ns": r"""namespace a { namespace b {
int f();
}}
namespace tiny { int x; }
extern "C" { void c(); }
#if X
#define Y 1
#if Z
#define W 2
#endif
#endif
""",
    "tmpl": r"""template <typename T> T identity(T v) { return v; }
template <typename T> requires std::integral<T> T add(T a, T b) { return a + b; }
[[nodiscard]] int f();
std::vector<std::pair<int,int>> v;
""",
    "cmt": r"""//comment without space
/// doc
int x; // trailing comment that is quite long and goes past the limit of the column for sure yes it does
/* a long block comment that should be reflowed when it exceeds the column limit of eighty characters here */
const char* s = "a very long string literal that goes beyond the column limit of the line for testing purposes";
""",
    "lambda": r"""void f() { auto l = [&](int a, int b) { return a + b; }; foo([&] { bar(); baz(); }, 1); std::sort(v.begin(), v.end(), [](int a, int b) { if (a < b) return true; return false; }); }
""",
    "ctrl": r"""void f(){ if(a){x();} else {y();} try{z();}catch(...){w();} do{q();}while(a); }
""",
    "nest": r"""namespace app {
class Widget {
public:
int get() const;
private:
int v;
};
extern "C" {
void c();
}
#if X
#define Y 1
#if Z
#define W 2
#endif
#endif
int f(int x) {
switch (x) {
case 1: {
return 1;
}
default:
return 0;
}
}
template <typename T> requires std::integral<T>
T add(T a, T b);
}
""",
}


# ----------------------------------------------------------------------------
# المجموعات (الأسئلة العامة) — كل مجموعة: اختيارات جاهزة + options للتفاصيل
# ----------------------------------------------------------------------------
def P(pid, label, desc, values):
    return {"id": pid, "label": label, "desc": desc, "values": values}


def O(key, title, choices, sample):
    return (key, title, choices, sample)


NESTED = {"NamespaceIndentation": "All", "IndentPPDirectives": "BeforeHash",
          "IndentExternBlock": "Indent", "IndentCaseLabels": "true",
          "IndentCaseBlocks": "true", "IndentAccessModifiers": "true",
          "IndentRequiresClause": "true", "IndentWrappedFunctionNames": "true"}

_BW = [
    ("AfterCaseLabel", "قوس case على سطر جديد؟"),
    ("AfterClass", "قوس class على سطر جديد؟"),
    ("AfterEnum", "قوس enum على سطر جديد؟"),
    ("AfterFunction", "قوس الدالة على سطر جديد؟"),
    ("AfterNamespace", "قوس namespace على سطر جديد؟"),
    ("AfterStruct", "قوس struct على سطر جديد؟"),
    ("AfterUnion", "قوس union على سطر جديد؟"),
    ("AfterExternBlock", "قوس extern على سطر جديد؟"),
    ("BeforeCatch", "catch على سطر جديد بعد } ؟"),
    ("BeforeElse", "else على سطر جديد بعد } ؟"),
    ("BeforeWhile", "while (بتاع do-while) على سطر جديد بعد } ؟"),
    ("BeforeLambdaBody", "قوس الـ lambda على سطر جديد؟"),
    ("IndentBraces", "تزحزح الأقواس نفسها؟"),
    ("SplitEmptyFunction", "دالة فاضية {} تتقسم على سطرين؟"),
    ("SplitEmptyRecord", "class/struct فاضي {} يتقسم على سطرين؟"),
    ("SplitEmptyNamespace", "namespace فاضي {} يتقسم على سطرين؟"),
]
_BW_OPTS = [O("BraceWrapping.AfterControlStatement", "قوس if/for/while على سطر جديد؟",
              "Never|MultiLine|Always", "ctrl")]
_BW_OPTS += [O("BraceWrapping." + k, t, B, "brace") for k, t in _BW]

_ALIGN4 = ("AlignConsecutiveAssignments", "AlignConsecutiveDeclarations",
           "AlignConsecutiveMacros", "AlignConsecutiveBitFields")
_ALIGN_CH = "None|Consecutive|AcrossEmptyLines|AcrossComments|AcrossEmptyLinesAndComments"


def _align(val, trailing, esc, arr):
    d = {k: val for k in _ALIGN4}
    d.update({"AlignTrailingComments": trailing, "AlignEscapedNewlines": esc,
              "AlignArrayOfStructures": arr})
    return d


GROUPS_DEF = [
    {"id": "nested", "title": "الإزاحة: اللي متداخل يطلع مسافة لقدّام",
     "desc": "قرارك: أي حاجة متداخلة (namespace و#if و extern و case و public: ...) تطلع مسافة لقدّام عشان القراءة أحسن.",
     "sample": "nest",
     "presets": [P("nested", "المتداخل كله يطلع لقدّام (قرارك)",
                   "namespace و#if و extern \"C\" و case و public: و requires", NESTED),
                 P("llvm", "LLVM", "من غير إزاحة إضافية للمتداخل", {})],
     "options": [
         O("NamespaceIndentation", "إزاحة محتوى الـ namespace", "None|Inner|All", "ns"),
         O("IndentPPDirectives", "إزاحة أوامر الـ preprocessor (#if ...)", "None|AfterHash|BeforeHash|Leave", "ns"),
         O("IndentExternBlock", "إزاحة محتوى extern \"C\"", "AfterExternBlock|NoIndent|Indent", "ns"),
         O("IndentCaseLabels", "إزاحة case جوّه switch؟", B, "basic"),
         O("IndentCaseBlocks", "إزاحة الأقواس بعد case؟", B, "brace"),
         O("IndentAccessModifiers", "إزاحة محتوى الـ class بعد public:/private: مستوى زيادة؟", B, "basic"),
         O("IndentRequiresClause", "إزاحة requires clause؟", B, "tmpl"),
         O("IndentWrappedFunctionNames", "إزاحة اسم الدالة لو نزل سطر جديد؟", B, "break"),
         O("LambdaBodyIndentation", "إزاحة جسم الـ lambda", "Signature|OuterScope", "lambda"),
         O("RequiresExpressionIndentation", "إزاحة جسم requires expression", "OuterScope|Keyword", "tmpl"),
     ]},

    {"id": "columns", "title": "أقصى طول للسطر (ColumnLimit)",
     "desc": "السطر اللي أطول من كده clang-format بيكسّره.", "sample": "break",
     "presets": [P("c80", "80", "الكلاسيك", {"ColumnLimit": "80"}),
                 P("c100", "100", "وسط", {"ColumnLimit": "100"}),
                 P("c120", "120", "اخترته قبل كده", {"ColumnLimit": "120"}),
                 P("c0", "بدون حد", "ما يكسّرش أي سطر", {"ColumnLimit": "0"})],
     "options": []},

    {"id": "braces", "title": "أسلوب الأقواس { }",
     "desc": "مكان القوس { في الدوال والكلاسات والـ if/for. لو عايز استثناء (مثلاً Allman للكلاسات بس) ادخل التفاصيل.",
     "sample": "brace",
     "presets": [P("attach", "Attach (K&R)", "القوس على نفس السطر", {"BreakBeforeBraces": "Attach"}),
                 P("allman", "Allman", "كل { على سطر جديد", {"BreakBeforeBraces": "Allman"}),
                 P("stroustrup", "Stroustrup", "زي Attach بس else/catch على سطر جديد", {"BreakBeforeBraces": "Stroustrup"}),
                 P("linux", "Linux", "سطر جديد للدوال والكلاسات، والباقي Attach", {"BreakBeforeBraces": "Linux"}),
                 P("mozilla", "Mozilla", "قريب من Linux مع الـ enum", {"BreakBeforeBraces": "Mozilla"}),
                 P("webkit", "WebKit", "سطر جديد لقوس الدالة بس", {"BreakBeforeBraces": "WebKit"}),
                 P("gnu", "GNU", "كل الأقواس على سطر جديد ومزحزحة", {"BreakBeforeBraces": "GNU"}),
                 P("whitesmiths", "Whitesmiths", "زي Allman والقوس نفسه مزحزح", {"BreakBeforeBraces": "Whitesmiths"})],
     "options": _BW_OPTS + [
         O("Cpp11BracedListStyle", "أسلوب Braced List بتاع C++11", "true|false|Block|FirstLine|AlignFirstComment", "spaces"),
         O("InsertBraces", "يضيف {} تلقائيًا بعد if/for/while لو ناقصة؟", B, "short"),
         O("RemoveBracesLLVM", "يشيل {} الزيادة (أسلوب LLVM)؟", B, "short"),
         O("RemoveSemicolon", "يشيل ; الزيادة بعد جسم الدالة؟", B, "short"),
     ]},

    {"id": "short", "title": "الكتل القصيرة على سطر واحد",
     "desc": "الدوال و if والحلقات والـ lambda القصيرة: على سطر واحد ولا سطور منفصلة؟",
     "sample": "short",
     "presets": [P("none", "كله سطور منفصلة", "مفيش حاجة بتتحط على سطر واحد",
                   {"AllowShortFunctionsOnASingleLine": "None", "AllowShortIfStatementsOnASingleLine": "Never",
                    "AllowShortLoopsOnASingleLine": "false", "AllowShortBlocksOnASingleLine": "Never",
                    "AllowShortCaseLabelsOnASingleLine": "false", "AllowShortLambdasOnASingleLine": "None",
                    "AllowShortEnumsOnASingleLine": "false", "AllowShortNamespacesOnASingleLine": "false"}),
                 P("mid", "الفاضي والـ lambda القصيرة بس", "الدالة الفاضية {} والـ lambda على سطر واحد",
                   {"AllowShortFunctionsOnASingleLine": "Empty", "AllowShortIfStatementsOnASingleLine": "Never",
                    "AllowShortLoopsOnASingleLine": "false", "AllowShortBlocksOnASingleLine": "Empty",
                    "AllowShortCaseLabelsOnASingleLine": "false", "AllowShortLambdasOnASingleLine": "Inline",
                    "AllowShortEnumsOnASingleLine": "false", "AllowShortNamespacesOnASingleLine": "false"}),
                 P("all", "كله على سطر واحد لو يتحمل", "لو الكود قصير يتحط على سطر",
                   {"AllowShortFunctionsOnASingleLine": "All", "AllowShortIfStatementsOnASingleLine": "AllIfsAndElse",
                    "AllowShortLoopsOnASingleLine": "true", "AllowShortBlocksOnASingleLine": "Always",
                    "AllowShortCaseLabelsOnASingleLine": "true", "AllowShortLambdasOnASingleLine": "All",
                    "AllowShortEnumsOnASingleLine": "true", "AllowShortNamespacesOnASingleLine": "true"}),
                 P("llvm", "LLVM", "الافتراضي", {})],
     "options": [
         O("AllowShortFunctionsOnASingleLine", "الدوال القصيرة على سطر واحد؟", "None|InlineOnly|Empty|Inline|All", "short"),
         O("AllowShortIfStatementsOnASingleLine", "if القصيرة على سطر واحد؟", "Never|WithoutElse|OnlyFirstIf|AllIfsAndElse", "short"),
         O("AllowShortLoopsOnASingleLine", "الحلقات القصيرة على سطر واحد؟", B, "short"),
         O("AllowShortBlocksOnASingleLine", "الـ blocks القصيرة { } على سطر واحد؟", "Never|Empty|Always", "short"),
         O("AllowShortCaseLabelsOnASingleLine", "case القصيرة على سطر واحد؟", B, "short"),
         O("AllowShortCaseExpressionOnASingleLine", "case expression القصيرة على سطر واحد؟", B, "short"),
         O("AllowShortLambdasOnASingleLine", "الـ lambdas القصيرة على سطر واحد؟", "None|Empty|Inline|All", "short"),
         O("AllowShortEnumsOnASingleLine", "enum القصير على سطر واحد؟", B, "short"),
         O("AllowShortNamespacesOnASingleLine", "namespace القصير على سطر واحد؟", B, "ns"),
         O("EnumTrailingComma", "الفاصلة الأخيرة في enum", "Leave|Insert|Remove", "short"),
     ]},

    {"id": "call", "title": "تكسير الاستدعاءات والتعريفات (arguments / parameters)",
     "desc": "لو الاستدعاء أو تعريف الدالة طويل: يتحشر في أقل أسطر، ولا واحد في كل سطر، ولا القوس يتفتح ويتقفل على سطره؟",
     "sample": "call",
     "presets": [P("llvm", "حشر وتحاذي (LLVM)", "الـ arguments متحاذية بعد القوس وبتتحشر في أقل أسطر", {}),
                 P("one", "واحد في كل سطر", "كل argument/parameter في سطر لوحده لو اتكسّر",
                   {"PackArguments.BinPack": "OnePerLine", "PackParameters.BinPack": "OnePerLine"}),
                 P("block", "Block: القوس يفتح ويقفل على سطره",
                   "بعد ( ينزل سطر، والـ ) على سطر لوحده، والمحتوى مزحزح 4",
                   {"AlignAfterOpenBracket": "false", "BreakAfterOpenBracketFunction": "true",
                    "BreakBeforeCloseBracketFunction": "true", "BreakAfterOpenBracketBracedList": "true",
                    "BreakBeforeCloseBracketBracedList": "true"})],
     "options": [
         O("AlignAfterOpenBracket", "محاذاة ما بعد القوس المفتوح (عند الكسر)", B, "call"),
         O("BreakAfterOpenBracketFunction", "سطر جديد بعد ( في الدوال؟", B, "call"),
         O("BreakBeforeCloseBracketFunction", "ـ ) على سطر لوحده في الدوال؟", B, "call"),
         O("BreakAfterOpenBracketIf", "سطر جديد بعد ( في if؟", B, "call"),
         O("BreakBeforeCloseBracketIf", "ـ ) على سطر لوحده في if؟", B, "call"),
         O("BreakAfterOpenBracketLoop", "سطر جديد بعد ( في الحلقات؟", B, "call"),
         O("BreakBeforeCloseBracketLoop", "ـ ) على سطر لوحده في الحلقات؟", B, "call"),
         O("BreakAfterOpenBracketSwitch", "سطر جديد بعد ( في switch؟", B, "call"),
         O("BreakBeforeCloseBracketSwitch", "ـ ) على سطر لوحده في switch؟", B, "call"),
         O("BreakAfterOpenBracketBracedList", "سطر جديد بعد { في القوائم؟", B, "call"),
         O("BreakBeforeCloseBracketBracedList", "ـ } على سطر لوحده في القوائم؟", B, "call"),
         O("PackArguments.BinPack", "arguments الاستدعاء", "BinPack|OnePerLine|AlwaysOnePerLine", "call"),
         O("PackParameters.BinPack", "parameters التعريف", "BinPack|OnePerLine|AlwaysOnePerLine", "call"),
         O("BreakFunctionDeclarationParameters", "كل parameter في سطر في الـ declaration؟", B, "call"),
         O("BreakFunctionDefinitionParameters", "كل parameter في سطر في الـ definition؟", B, "call"),
         O("AllowAllArgumentsOnNextLine", "كل الـ arguments تنزل سطر واحد جديد؟", B, "call"),
         O("AllowAllParametersOfDeclarationOnNextLine", "كل الـ parameters تنزل سطر واحد جديد؟", B, "call"),
         O("AlignOperands", "محاذاة operands في التعبيرات", "DontAlign|Align|AlignAfterOperator", "call"),
         O("BreakBeforeBinaryOperators", "العامل (&& + ...) قبل ولا بعد كسر السطر؟", "None|NonAssignment|All", "break"),
         O("BreakBeforeTernaryOperators", "? و : في أول السطر؟", B, "break"),
     ]},

    {"id": "decl", "title": "تكسير التعريفات (template / constructor / وراثة)",
     "desc": "سطر template لوحده، initializer list بتاع الـ constructor، قائمة الوراثة...",
     "sample": "break",
     "presets": [P("llvm", "LLVM", "الافتراضي", {}),
                 P("comma", "الفاصلة الأول (comma-first)", "الفاصلة في أول السطر في initializers والوراثة",
                   {"BreakConstructorInitializers": "BeforeComma", "BreakInheritanceList": "BeforeComma"}),
                 P("tpl", "template على سطر لوحده دايمًا", "سطر template<...> منفصل دايمًا",
                   {"BreakTemplateDeclarations": "Yes"})],
     "options": [
         O("BreakAfterReturnType", "نوع الإرجاع على سطر لوحده؟", "None|All|TopLevel|AllDefinitions|TopLevelDefinitions", "break"),
         O("BreakTemplateDeclarations", "سطر template<...> لوحده؟", "Yes|No|MultiLine|Leave", "tmpl"),
         O("BreakConstructorInitializers", "تكسير initializer list بتاع الـ constructor", "BeforeColon|BeforeComma|AfterColon", "break"),
         O("PackConstructorInitializers", "تجميع initializers", "Never|BinPack|CurrentLine|NextLine|NextLineOnly", "break"),
         O("BreakInheritanceList", "تكسير قائمة الوراثة", "BeforeColon|BeforeComma|AfterColon|AfterComma", "break"),
         O("BreakStringLiterals", "يكسّر النصوص الطويلة؟", B, "cmt"),
         O("BreakAfterAttributes", "سطر جديد بعد الـ attributes [[...]]؟", "Always|Leave|Never", "tmpl"),
         O("BreakBeforeTemplateCloser", "ـ > بتاع template على سطر لوحده؟", B, "tmpl"),
     ]},

    {"id": "align", "title": "المحاذاة (= وأسماء المتغيّرات والتعليقات والماكرو)",
     "desc": "يحاذي العلامات والأسماء المتتالية في أعمدة ولا يسيبها على طبيعتها؟",
     "sample": "align",
     "presets": [P("llvm", "LLVM", "من غير محاذاة للمتتالي (والتعليقات متحاذية)", {}),
                 P("off", "من غير أي محاذاة", "حتى التعليقات اللي في آخر السطور",
                   _align("None", "false", "DontAlign", "None")),
                 P("cons", "محاذاة المتتالي", "= والأسماء والماكرو والـ bit fields المتتالية",
                   _align("Consecutive", "true", "Left", "Left")),
                 P("strong", "محاذاة قوية", "حتى لو بينهم أسطر فاضية أو تعليقات",
                   _align("AcrossEmptyLinesAndComments", "true", "Left", "Left"))],
     "options": [O(k, t, _ALIGN_CH, "align") for k, t in [
         ("AlignConsecutiveAssignments", "محاذاة علامات = المتتالية"),
         ("AlignConsecutiveDeclarations", "محاذاة أسماء المتغيّرات المتتالية"),
         ("AlignConsecutiveMacros", "محاذاة الـ #define المتتالية"),
         ("AlignConsecutiveBitFields", "محاذاة الـ bit fields")]] + [
         O("AlignTrailingComments", "محاذاة التعليقات اللي في آخر السطور؟", B, "align"),
         O("AlignEscapedNewlines", "محاذاة علامة \\ في الماكرو", "DontAlign|Left|LeftWithLastLine|Right", "align"),
         O("AlignArrayOfStructures", "محاذاة مصفوفة الـ structs", "None|Left|Right", "align"),
     ]},

    {"id": "pointers", "title": "المؤشرات والمراجع (* و &)",
     "desc": "الـ * والـ & ملزوقين في النوع ولا في الاسم؟ لو عايز * غير & ادخل التفاصيل.",
     "sample": "ptr",
     "presets": [P("right", "Right: int *p و int &r", "ملزوقين في الاسم (LLVM)",
                   {"PointerAlignment": "Right", "ReferenceAlignment": "Pointer", "DerivePointerAlignment": "false"}),
                 P("left", "Left: int* p و int& r", "ملزوقين في النوع",
                   {"PointerAlignment": "Left", "ReferenceAlignment": "Pointer", "DerivePointerAlignment": "false"}),
                 P("middle", "Middle: int * p و int & r", "مسافة من الناحيتين",
                   {"PointerAlignment": "Middle", "ReferenceAlignment": "Pointer", "DerivePointerAlignment": "false"})],
     "options": [
         O("PointerAlignment", "مكان * في المؤشرات", "Left|Right|Middle", "ptr"),
         O("ReferenceAlignment", "مكان & في المراجع", "Pointer|Left|Right|Middle", "ptr"),
         O("DerivePointerAlignment", "يستنتج مكان * من الكود الموجود؟", B, "ptr"),
         O("SpaceAroundPointerQualifiers", "مسافة حوالين const بعد *", "Default|Before|After|Both", "ptr"),
         O("QualifierAlignment", "مكان const (const int ولا int const)", "Leave|Left|Right", "ptr"),
     ]},

    {"id": "spaces", "title": "المسافات (قبل وبعد الأقواس والعلامات)",
     "desc": "مسافات بعد الـ cast و! وقبل القوس والـ : وجوّه <> ...",
     "sample": "spaces",
     "presets": [P("llvm", "LLVM", "الافتراضي", {}),
                 P("more", "مسافات أكتر", "مسافة بعد (int) وبعد ! وقبل { في v{1,2}",
                   {"SpaceAfterCStyleCast": "true", "SpaceAfterLogicalNot": "true", "SpaceBeforeCpp11BracedList": "true"}),
                 P("tight", "مضغوط", "if(x) من غير مسافة، وبدون مسافة قبل : في الوراثة والـ constructor",
                   {"SpaceBeforeParens": "Never", "SpaceBeforeCtorInitializerColon": "false",
                    "SpaceBeforeInheritanceColon": "false", "SpaceBeforeRangeBasedForLoopColon": "false"})],
     "options": [
         O("SpaceAfterCStyleCast", "مسافة بعد (int)x؟", B, "spaces"),
         O("SpaceAfterLogicalNot", "مسافة بعد ! ؟", B, "spaces"),
         O("SpaceAfterTemplateKeyword", "مسافة بعد كلمة template؟", B, "spaces"),
         O("SpaceAfterOperatorKeyword", "مسافة بعد كلمة operator؟", B, "spaces"),
         O("SpaceBeforeAssignmentOperators", "مسافة قبل = ؟", B, "spaces"),
         O("SpaceBeforeCaseColon", "مسافة قبل : في case؟", B, "basic"),
         O("SpaceBeforeCpp11BracedList", "مسافة قبل { في v{1,2}؟", B, "spaces"),
         O("SpaceBeforeCtorInitializerColon", "مسافة قبل : في الـ constructor؟", B, "basic"),
         O("SpaceBeforeInheritanceColon", "مسافة قبل : في الوراثة؟", B, "spaces"),
         O("SpaceBeforeParens", "مسافة قبل ( في if/for/while والدوال",
           "Never|ControlStatements|ControlStatementsExceptControlMacros|NonEmptyParentheses|Always", "spaces"),
         O("SpaceBeforeRangeBasedForLoopColon", "مسافة قبل : في range-for؟", B, "spaces"),
         O("SpaceBeforeSquareBrackets", "مسافة قبل [ ؟", B, "spaces"),
         O("SpaceInEmptyBraces", "مسافة جوّه {} الفاضية", "Never|Block|Always", "spaces"),
         O("SpacesInAngles", "مسافات جوّه < >", "Never|Always|Leave", "spaces"),
         O("SpacesInContainerLiterals", "مسافات جوّه container literals؟", B, "spaces"),
         O("SpacesInSquareBrackets", "مسافات جوّه [ ]؟", B, "spaces"),
         O("BitFieldColonSpacing", "مسافات حوالين : في الـ bit fields", "Both|None|Before|After", "spaces"),
     ]},

    {"id": "lines", "title": "الأسطر الفاضية",
     "desc": "كام سطر فاضي يتساب، وفاصل بين التعريفات، وحوالين public:/private:",
     "sample": "blank",
     "presets": [P("llvm", "LLVM", "الافتراضي", {}),
                 P("tidy", "مرتّب: سطر فاضي بين التعريفات", "فاصل بين الدوال والكلاسات وقبل public:",
                   {"SeparateDefinitionBlocks": "Always", "EmptyLineBeforeAccessModifier": "Always",
                    "KeepEmptyLines.AtStartOfBlock": "false"}),
                 P("less", "أقل أسطر فاضية", "يشيل الفاضي من أول الـ block وأول الملف",
                   {"KeepEmptyLines.AtStartOfBlock": "false", "KeepEmptyLines.AtStartOfFile": "false",
                    "SeparateDefinitionBlocks": "Never", "EmptyLineBeforeAccessModifier": "Never"})],
     "options": [
         O("MaxEmptyLinesToKeep", "أقصى عدد أسطر فاضية متتالية", "0|1|2|3", "blank"),
         O("KeepEmptyLines.AtStartOfBlock", "يسيب سطر فاضي في أول الـ block؟", B, "blank"),
         O("KeepEmptyLines.AtStartOfFile", "يسيب أسطر فاضية في أول الملف؟", B, "blank"),
         O("KeepEmptyLines.AtEndOfFile", "يسيب أسطر فاضية في آخر الملف؟", B, "blank"),
         O("SeparateDefinitionBlocks", "فصل التعريفات بسطر فاضي", "Leave|Always|Never", "blank"),
         O("EmptyLineAfterAccessModifier", "سطر فاضي بعد public:/private:", "Never|Leave|Always", "blank"),
         O("EmptyLineBeforeAccessModifier", "سطر فاضي قبل public:/private:", "Never|Leave|LogicalBlock|Always", "blank"),
         O("RemoveEmptyLinesInUnwrappedLines", "يشيل الأسطر الفاضية جوّه السطر المكسّر؟", B, "blank"),
     ]},

    {"id": "comments", "title": "التعليقات",
     "desc": "المسافة قبل التعليق اللي في آخر السطر وبعد //، وإعادة تقطيع التعليقات الطويلة.",
     "sample": "cmt",
     "presets": [P("llvm", "LLVM", "مسافة واحدة قبل التعليق، ويقطّع الطويل", {}),
                 P("two", "مسافتين قبل التعليق", "int x;  // comment", {"SpacesBeforeTrailingComments": "2"}),
                 P("noreflow", "من غير إعادة تقطيع", "ما يلمسش طول التعليقات", {"ReflowComments": "Never"})],
     "options": [
         O("ReflowComments", "إعادة تقطيع التعليقات الطويلة", "Never|IndentOnly|Always", "cmt"),
         O("SpacesInLineCommentPrefix.Minimum", "أقل عدد مسافات بعد //", "0|1|2", "cmt"),
         O("SpacesBeforeTrailingComments", "مسافات قبل التعليق في آخر السطر", "1|2|3|4", "align"),
     ]},

    {"id": "includes", "title": "الـ #include و using",
     "desc": "ترتيب الـ includes وتجميعها في blocks وترتيب using declarations.",
     "sample": "incl",
     "presets": [P("llvm", "LLVM", "بيرتّب أبجديًا ويسيب الـ blocks", {}),
                 P("regroup", "ترتيب وتجميع في blocks", "يقسّمهم حسب النوع (Regroup)", {"IncludeBlocks": "Regroup"}),
                 P("nosort", "من غير ترتيب", "يسيب الـ includes زي ما هي", {"SortIncludes": "Never"})],
     "options": [
         O("SortIncludes", "ترتيب الـ #include", "CaseSensitive|CaseInsensitive|Never", "incl"),
         O("IncludeBlocks", "تجميع الـ includes في blocks", "Preserve|Merge|Regroup", "incl"),
         O("SortUsingDeclarations", "ترتيب using declarations", "Never|Lexicographic|LexicographicNumeric", "incl"),
     ]},

    {"id": "namespaces", "title": "الـ namespaces (غير الإزاحة)",
     "desc": "تعليق // namespace x عند القوس الأخير، ودمج المتداخلة، والأسطر الفاضية حوالين المحتوى.",
     "sample": "ns",
     "presets": [P("llvm", "LLVM", "الافتراضي", {}),
                 P("compact", "مدمج: namespace a::b", "يدمج المتداخلة في سطر", {"CompactNamespaces": "true"}),
                 P("wrap", "سطر فاضي حوالين المحتوى", "سطر فاضي بعد { وقبل } بتاع الـ namespace",
                   {"WrapNamespaceBodyWithEmptyLines": "Always"})],
     "options": [
         O("FixNamespaceComments", "يضيف تعليق // namespace x عند القوس الأخير؟", B, "ns"),
         O("CompactNamespaces", "يدمج namespaces المتداخلة في سطر؟", B, "ns"),
         O("ShortNamespaceLines", "أقصى طول للـ namespace القصير", "0|1|2|3|5", "ns"),
         O("AllowShortNamespacesOnASingleLine", "namespace القصير على سطر واحد؟", B, "ns"),
         O("WrapNamespaceBodyWithEmptyLines", "أسطر فاضية حوالين محتوى الـ namespace", "Never|Always|Leave", "ns"),
     ]},

    {"id": "concepts", "title": "C++20: requires و concepts",
     "desc": "مكان requires clause.", "sample": "tmpl",
     "presets": [P("llvm", "OwnLine (LLVM)", "requires على سطر لوحده", {}),
                 P("prec", "WithPreceding", "مع اللي قبله", {"RequiresClausePosition": "WithPreceding"}),
                 P("foll", "WithFollowing", "مع اللي بعده", {"RequiresClausePosition": "WithFollowing"}),
                 P("single", "SingleLine", "على سطر واحد لو يتحمل", {"RequiresClausePosition": "SingleLine"})],
     "options": [
         O("RequiresClausePosition", "مكان requires clause",
           "OwnLine|OwnLineWithBrace|WithPreceding|WithFollowing|SingleLine", "tmpl"),
         O("BreakBeforeConceptDeclarations", "تكسير قبل concept", "Never|Allowed|Always", "tmpl"),
         O("AllowShortCompoundRequirementOnASingleLine", "compound requirement القصير على سطر؟", B, "tmpl"),
     ]},

    {"id": "misc", "title": "نهاية السطر وآخر الملف والإصدار",
     "desc": "LF ولا CRLF، سطر جديد في آخر الملف، وإصدار C++ المستهدف.",
     "sample": "blank",
     "presets": [P("llvm", "LLVM", "DeriveLF ومن غير سطر في الآخر", {}),
                 P("lf", "LF + سطر جديد في الآخر", "الأنسب مع git",
                   {"LineEnding": "LF", "InsertNewlineAtEOF": "true"}),
                 P("crlf", "CRLF + سطر جديد في الآخر", "نهاية سطر ويندوز",
                   {"LineEnding": "CRLF", "InsertNewlineAtEOF": "true"})],
     "options": [
         O("LineEnding", "نهاية السطر (مش بتبان في المعاينة)", "LF|CRLF|DeriveLF|DeriveCRLF", "blank"),
         O("InsertNewlineAtEOF", "سطر جديد في آخر الملف؟", B, "blank"),
         O("Standard", "إصدار C++ المستهدف", "Latest|c++03|c++11|c++14|c++17|c++20|Auto", "spaces"),
     ]},
]

INITIAL = {"nested": "nested", "columns": "c120"}
ASKED_TOP = set(FIXED)
for _g in GROUPS_DEF:
    for _p in _g["presets"]:
        ASKED_TOP |= {k.split(".")[0] for k in _p["values"]}
    for _o in _g["options"]:
        ASKED_TOP.add(_o[0].split(".")[0])


# ----------------------------------------------------------------------------
# clang-format helpers
# ----------------------------------------------------------------------------
def run(args, stdin=""):
    p = subprocess.run([CF] + args, input=stdin.encode("utf-8"),
                       capture_output=True, timeout=60)
    return (p.returncode,
            p.stdout.decode("utf-8", "replace").replace("\r\n", "\n"),
            p.stderr.decode("utf-8", "replace").replace("\r\n", "\n"))


def parse_dump(text):
    blocks, order, cur = {}, [], None
    for line in text.splitlines():
        if not line.strip() or line.startswith(("---", "...")):
            continue
        m = re.match(r"^([A-Za-z_]\w*):\s*(.*)$", line)
        if m:
            cur = m.group(1)
            blocks[cur] = {"val": m.group(2).strip(), "sub": {}}
            order.append(cur)
        elif cur:
            m2 = re.match(r"^\s+([A-Za-z_]\w*):\s*(.*)$", line)
            if m2:
                blocks[cur]["sub"][m2.group(1)] = m2.group(2).strip()
    return blocks, order


def block_text(text, key):
    """نص الـ option (أو الـ sub-option) من ناتج --dump-config، موحّد المسافات."""
    top, _, sub = key.partition(".")
    out, inb = [], False
    for ln in text.splitlines():
        m = re.match(r"^([A-Za-z_]\w*):", ln)
        if m:
            if inb:
                break
            inb = (m.group(1) == top)
            if inb:
                out.append(re.sub(r"\s+", " ", ln.strip()))
        elif inb:
            out.append(re.sub(r"\s+", " ", ln.strip()))
    if not sub:
        return "\n".join(out)
    for ln in out[1:]:
        if ln.startswith(sub + ":"):
            return ln
    return None


DUMP, ORDER = {}, []


def overrides_text(ans, with_base=True):
    flat, nested = {}, {}
    for k, v in ans.items():
        if "." in k:
            a, b = k.split(".", 1)
            nested.setdefault(a, {})[b] = v
        else:
            flat[k] = v
    lines = (["BasedOnStyle: LLVM"] if with_base else []) + ["Language: Cpp"]
    for k, v in flat.items():
        lines.append("%s: %s" % (k, v))
    for a, d in nested.items():
        lines.append("%s:" % a)
        for b, v in d.items():
            lines.append("  %s: %s" % (b, v))
    return "\n".join(lines) + "\n"


def write_cfg(d, name, text):
    p = os.path.join(d, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return p


def fmt_with(cfg_path, code):
    return run(["-style=file:" + cfg_path, "--assume-filename=sample.cpp"], code)


@functools.lru_cache(maxsize=4096)
def _run_cfg(cfg_text, mode, sample):
    with tempfile.TemporaryDirectory() as d:
        cfg = write_cfg(d, "cfg.yaml", cfg_text)
        if mode == "dump":
            return run(["-style=file:" + cfg, "--dump-config", "--assume-filename=a.cpp"])
        return fmt_with(cfg, SAMPLES[sample])


def normalize(ans):
    """يضيف القيم الثابتة، ولو اتعدّل أي BraceWrapping.* يحوّل لـ Custom
    ويكمّل باقي الأقواس بقيم الـ preset المختار."""
    ans = {**FIXED, **ans}
    if any(k.startswith("BraceWrapping.") for k in ans):
        base = {k: v for k, v in ans.items() if not k.startswith("BraceWrapping.")}
        rc, out, _ = _run_cfg(overrides_text(base), "dump", "")
        sub = parse_dump(out)[0].get("BraceWrapping", {}).get("sub", {}) if rc == 0 else {}
        merged = {"BraceWrapping." + k: v for k, v in sub.items()}
        merged.update({k: v for k, v in ans.items() if k.startswith("BraceWrapping.")})
        ans = {**base, "BreakBeforeBraces": "Custom", **merged}
    return ans


# ---------- تلوين الفروق ----------
def _chars(x, y):
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if tag != "equal" and i2 > i1:
            out.append([i1, i2])
    return out


def _mark(r, o):
    a, b = r["lines"], o["lines"]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for k, i in enumerate(range(i1, i2)):
            rng = r["changed"].setdefault(i, [])
            if tag == "replace" and (j1 + k) < j2:
                rng.extend(_chars(a[i], b[j1 + k]))
            else:
                rng.append([0, len(a[i])])
        if (j2 - j1) > (i2 - i1):
            r["missing"].add(i2)


def api_preview_choices(data):
    base, sample, choices = data["answers"], data["sample"], data["choices"]

    def one(ch):
        vals = ch["values"]
        cfg = overrides_text(normalize({**base, **vals}))
        rc, out, err = _run_cfg(cfg, "fmt", sample)
        if rc != 0:
            return {"ok": False, "error": (err.strip().splitlines() or ["error"])[0][:200]}
        item = {"ok": True, "lines": out.rstrip("\n").split("\n"), "changed": {}, "missing": set()}
        rc2, d1, _ = _run_cfg(cfg, "dump", "")
        bcfg = overrides_text(normalize({k: v for k, v in base.items() if k not in vals}))
        rc3, d2, _ = _run_cfg(bcfg, "dump", "")
        item["is_base"] = (rc2 == 0 and rc3 == 0 and
                           all(block_text(d1, k) == block_text(d2, k) for k in vals))
        return item

    with ThreadPoolExecutor(8) as ex:
        items = list(ex.map(one, choices))
    good = [it for it in items if it["ok"]]
    for it in good:
        for o in good:
            if o is not it:
                _mark(it, o)
    for it in good:
        it["missing"] = sorted(it["missing"])
    return {"ok": True, "items": items}


def api_finish(data):
    cfg_base = overrides_text(normalize(data["answers"]))
    rc, out, err = _run_cfg(cfg_base, "dump", "")
    if rc != 0:
        return {"ok": False, "error": err.strip()[:500]}
    final = re.sub(r"(?m)^BasedOnStyle:.*\n", "", out)
    if not final.startswith("---"):
        final = "---\n" + final
    bad = []
    with tempfile.TemporaryDirectory() as d:
        cfg_final = write_cfg(d, "final.yaml", final)
        for name, code in SAMPLES.items():
            r1 = _run_cfg(cfg_base, "fmt", name)
            r2 = fmt_with(cfg_final, code)
            if r1[0] != 0 or r2[0] != 0 or r1[1] != r2[1]:
                bad.append(name)
    keys_final = set(parse_dump(final)[0])
    absent = [k for k in ORDER if k not in keys_final and k != "BasedOnStyle"]
    not_asked = [k for k in ORDER if k not in ASKED_TOP and k != "BasedOnStyle"]
    return {"ok": True, "text": final, "mismatch": bad, "absent": absent,
            "not_asked": not_asked, "total": len(keys_final)}


def api_save(data):
    d = data.get("dir") or os.getcwd()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, ".clang-format")
    if os.path.exists(path):
        shutil.copyfile(path, path + ".bak")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(data["text"])
    return {"ok": True, "path": os.path.abspath(path)}


def api_init():
    rc, ver, _ = run(["--version"])
    groups, missing = [], []
    for g in GROUPS_DEF:
        opts = []
        for key, title, ch, sample in g["options"]:
            choices = []
            for tok in ch.split("|"):
                v, _, l = tok.partition("~")
                choices.append({"v": v, "l": l or None})
            miss = key.split(".")[0] not in DUMP
            if miss:
                missing.append(key)
            opts.append({"key": key, "title": title, "choices": choices,
                         "sample": sample, "missing": miss})
        d = {k: g[k] for k in ("id", "title", "desc", "sample", "presets")}
        d["options"] = opts
        groups.append(d)
    return {"version": ver.strip(), "groups": groups, "samples": SAMPLES,
            "cwd": os.getcwd(), "initial": INITIAL, "missing": missing}


# ----------------------------------------------------------------------------
# HTTP server + واجهة المتصفح
# ----------------------------------------------------------------------------
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, ctype="application/json; charset=utf-8", code=200):
        b = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _host_ok(self):
        return (self.headers.get("Host") or "").startswith(("127.0.0.1", "localhost"))

    def do_GET(self):
        if not self._host_ok():
            return self._send("{}", code=403)
        if self.path in ("/", "/index.html"):
            self._send(HTML, "text/html; charset=utf-8")
        elif self.path == "/api/init":
            self._send(json.dumps(api_init()))
        else:
            self._send("{}", code=404)

    def do_POST(self):
        if not self._host_ok():
            return self._send("{}", code=403)
        n = int(self.headers.get("Content-Length") or 0)
        data = json.loads(self.rfile.read(n) or b"{}")
        try:
            fn = {"/api/preview_choices": api_preview_choices, "/api/finish": api_finish,
                  "/api/save": api_save}[self.path]
            res = fn(data)
        except Exception as e:  # noqa
            res = {"ok": False, "error": str(e)}
        self._send(json.dumps(res))


HTML = r'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>معالج clang-format</title>
<style>
:root{--bg:#10141a;--card:#1a2029;--bd:#2c3644;--tx:#e6edf3;--mut:#8b98a8;--ac:#4aa3ff;--ok:#3fb950;--bad:#f85149}
@media (prefers-color-scheme: light){:root{--bg:#f4f6f9;--card:#fff;--bd:#d0d7e0;--tx:#1b2430;--mut:#66758a;--ac:#0b6bcb;--ok:#1a7f37;--bad:#cf222e}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font-family:"Segoe UI",Tahoma,Arial,sans-serif;line-height:1.6}
header{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--bd);padding:10px 18px;z-index:5}
.top{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.bar{height:6px;background:var(--bd);border-radius:4px;margin-top:8px;overflow:hidden}
.bar i{display:block;height:100%;background:var(--ac);width:0}
main{max-width:1100px;margin:0 auto;padding:18px}
.grp{color:var(--ac);font-weight:600}
h2{margin:.2em 0}
.key{display:inline-block;color:var(--mut);font-family:Consolas,monospace;font-size:13px}
.lbl{margin:14px 0 6px;color:var(--mut);font-size:14px}
pre.code{margin:0;background:var(--bg);border:1px solid var(--bd);border-radius:8px;padding:10px;overflow:auto;font-family:Consolas,"Courier New",monospace;font-size:13px;direction:ltr;text-align:left;white-space:pre}
pre.small{font-size:12px;margin-top:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:12px}
.card{background:var(--card);border:2px solid var(--bd);border-radius:10px;padding:10px;cursor:pointer}
.card:hover{border-color:var(--ac)}
.card.cur{border-color:var(--ac)}
.card.sel{border-color:var(--ok);box-shadow:0 0 0 2px var(--ok) inset}
.card.bad{opacity:.55;cursor:not-allowed}
.chead{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;font-family:Consolas,monospace;direction:ltr}
.cdesc{color:var(--mut);font-size:13px;margin-bottom:6px}
.badge{background:var(--ac);color:#fff;border-radius:6px;padding:0 7px;font-size:12px;font-family:"Segoe UI",sans-serif}
.nav{display:flex;gap:10px;margin-top:14px;flex-wrap:wrap;align-items:center}
.qbox{margin-top:20px;padding:14px;border:1px solid var(--bd);border-radius:10px;background:var(--card)}
.qbox h3{margin:.1em 0}
button{background:var(--ac);color:#fff;border:0;border-radius:8px;padding:9px 18px;font-size:15px;cursor:pointer;font-family:inherit}
button.sec{background:transparent;color:var(--tx);border:1px solid var(--bd)}
button:disabled{opacity:.4;cursor:default}
.hint{color:var(--mut);font-size:14px}
textarea{width:100%;min-height:420px;direction:ltr;text-align:left;background:var(--bg);color:var(--tx);border:1px solid var(--bd);border-radius:8px;padding:10px;font-family:Consolas,monospace;font-size:13px}
input[type=text]{width:100%;direction:ltr;background:var(--bg);color:var(--tx);border:1px solid var(--bd);border-radius:8px;padding:8px;font-family:Consolas,monospace}
.rep li{margin:4px 0}.ok{color:var(--ok)}.bd{color:var(--bad)}
.ln{white-space:pre;min-height:1.4em}
.ln.chg{background:rgba(255,193,7,.14)}
.ln mark{background:rgba(255,193,7,.6);color:inherit;border-radius:3px}
.gap{color:var(--mut);text-align:center;direction:ltr}
.miss{color:var(--bad);font-size:12px;border-top:1px dashed var(--bad);margin:2px 0;direction:ltr;text-align:left;font-family:"Segoe UI",sans-serif}
details{margin:8px 0}summary{cursor:pointer;color:var(--mut)}
</style></head><body>
<header><div class="top"><b>معالج .clang-format لـ C++</b><span class="hint" id="ver"></span>
<span><button class="sec" id="fin">إنهاء الآن وإظهار الملف</button></span></div>
<div class="bar"><i id="pb"></i></div></header>
<main id="app">جاري التحميل...</main>
<script>
const $=s=>document.querySelector(s);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e;};
const api=(p,d)=>fetch(p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}).then(r=>r.json());
let info,G=[],ans={},sel={},gi=-1,mode='general',oi=0,focusMode=true;
const lab=c=>c.l||(c.v==='true'?'نعم (true)':c.v==='false'?'لا (false)':c.v);
function gkeys(g){const s=new Set();g.presets.forEach(p=>Object.keys(p.values).forEach(k=>s.add(k)));g.options.forEach(o=>s.add(o.key));return s;}
function baseAns(g){const o={},ks=gkeys(g);for(const k in ans)if(!ks.has(k))o[k]=ans[k];return o;}
function applyPreset(g,p){gkeys(g).forEach(k=>delete ans[k]);Object.assign(ans,p.values);sel[g.id]=p.id;}
function clearGroup(g){gkeys(g).forEach(k=>delete ans[k]);delete sel[g.id];}
const visOpts=g=>g.options.filter(o=>!o.missing);

async function init(){
  info=await (await fetch('/api/init')).json();G=info.groups;
  $('#ver').textContent=info.version;
  G.forEach(g=>{const pid=info.initial[g.id];if(pid){const p=g.presets.find(x=>x.id===pid);if(p)applyPreset(g,p);}});
  $('#fin').onclick=finish;
  render();
}
function setProgress(){const n=G.length;const p=gi<0?0:(gi+(mode==='drill'?0.5:0))/n;$('#pb').style.width=(100*p)+'%';}
function render(){if(gi<0)intro();else if(mode==='drill')renderDrill();else renderGeneral();}

function intro(){
  const app=$('#app');app.innerHTML='';setProgress();
  app.append(el('h2','','قبل ما نبدأ'));
  app.append(el('div','hint','بدل مئات الأسئلة: '+G.length+' سؤال عام بس. في كل سؤال بتختار اختيار جاهز (وبتشوف الفرق ملوّن)، وبعدها بنسألك لو فيه حاجة مختلفة تدخل عليها وتعدّلها.'));
  const ul=el('ul','rep');
  ['مسافات بس من غير Tab — ثابت','كل الإزاحات = 4 — ثابت','اللي متداخل بيطلع مسافة لقدّام — هتشوفه في أول سؤال وتقدر تعدّل فيه','أي option مش بنسأل عنه بيتكتب في الملف بقيمة LLVM'].forEach(t=>ul.append(el('li','',t)));
  app.append(ul);
  const b=el('button','','ابدأ ←');b.onclick=()=>{gi=0;mode='general';render();};app.append(b);
}

function lineEl(text,ranges,changed){
  const d=el('div','ln'+(changed?' chg':''));
  if(!text.length){d.textContent=changed?'↵ (سطر فاضي)':'\u00a0';return d;}
  const m=new Array(text.length).fill(false);
  (ranges||[]).forEach(([a,b])=>{for(let i=a;i<b&&i<text.length;i++)m[i]=true;});
  let i=0;
  while(i<text.length){let j=i;while(j<text.length&&m[j]===m[i])j++;
    const seg=text.slice(i,j);
    if(m[i])d.append(el('mark','',seg));else d.append(document.createTextNode(seg));
    i=j;}
  return d;
}
function rowsFor(it){
  const n=it.lines.length,chg=it.changed||{},miss=new Set(it.missing||[]);
  const keep=new Array(n).fill(!focusMode);
  if(focusMode){
    for(let i=0;i<n;i++)if(chg[i]!==undefined)for(let k=i-1;k<=i+1;k++)if(k>=0&&k<n)keep[k]=true;
    miss.forEach(p=>{for(let k=p-1;k<=p;k++)if(k>=0&&k<n)keep[k]=true;});
    if(!keep.some(x=>x))for(let i=0;i<Math.min(n,6);i++)keep[i]=true;
  }
  const rows=[];let gap=false;
  for(let i=0;i<=n;i++){
    if(miss.has(i))rows.push(el('div','miss','▲ هنا في اختيارات تانية فيه سطر زيادة مش موجود في ده'));
    if(i===n)break;
    if(keep[i]){gap=false;rows.push(lineEl(it.lines[i],chg[i],chg[i]!==undefined));}
    else if(!gap){gap=true;rows.push(el('div','gap','⋯'));}
  }
  return rows;
}

function mountPreview(host,defs,sample,base,baseLabel){
  const bar=el('div','lbl','الملوّن بالأصفر = الجزء اللي بيتغير بين الاختيارات. دوس على الاختيار اللي عايزه: ');
  const tg=el('button','sec',focusMode?'عرض الكود كامل':'عرض الجزء المتغيّر بس');bar.append(tg);host.append(bar);
  const msg=el('div','hint');host.append(msg);
  const grid=el('div','grid');host.append(grid);
  const cards=[],pres=[],badges=[];let items=null;
  const refresh=()=>{const any=defs.some(d=>d.selected());
    cards.forEach((c,i)=>{c.classList.toggle('sel',!!defs[i].selected());
      c.classList.toggle('cur',!any&&!!(items&&items[i]&&items[i].is_base));});};
  defs.forEach((d,i)=>{
    const card=el('div','card'),head=el('div','chead'),pre=el('pre','code','...');
    head.append(el('b','',d.label));
    const badge=el('span','badge','');badge.style.display='none';head.append(badge);
    card.append(head);
    if(d.desc)card.append(el('div','cdesc',d.desc));
    const vals=Object.entries(d.values);
    if(vals.length>1&&d.showValues!==false){const dt=el('details');dt.append(el('summary','','القيم ('+vals.length+')'));
      dt.append(el('pre','code small',vals.map(([k,v])=>k+': '+v).join('\n')));
      dt.onclick=e=>e.stopPropagation();card.append(dt);}
    card.append(pre);grid.append(card);
    cards.push(card);pres.push(pre);badges.push(badge);
    card.onclick=()=>{if(card.classList.contains('bad'))return;d.onPick();refresh();};
  });
  refresh();
  function draw(){
    if(!items)return;
    let any=false;
    items.forEach((it,i)=>{const pre=pres[i];pre.replaceChildren();
      if(!it.ok){cards[i].classList.add('bad');pre.append(document.createTextNode('❌ مش مدعوم في إصدارك: '+it.error));return;}
      if(it.is_base){badges[i].textContent=baseLabel;badges[i].style.display='';}
      if(Object.keys(it.changed||{}).length||(it.missing||[]).length)any=true;
      rowsFor(it).forEach(r=>pre.append(r));});
    msg.textContent=any?'':'الاختيارات دي شكلها واحد في المثال ده (مفيش فرق ظاهر) — اختار اللي تحبه.';
    refresh();
  }
  tg.onclick=()=>{focusMode=!focusMode;tg.textContent=focusMode?'عرض الكود كامل':'عرض الجزء المتغيّر بس';draw();};
  api('/api/preview_choices',{answers:base,sample:sample,choices:defs.map(d=>({values:d.values}))}).then(r=>{
    if(!r.items){msg.textContent='خطأ: '+(r.error||'');return;}
    items=r.items;draw();});
}

function renderGeneral(){
  const g=G[gi],app=$('#app');app.innerHTML='';setProgress();
  app.append(el('div','grp','سؤال '+(gi+1)+' من '+G.length));
  app.append(el('h2','',g.title));
  app.append(el('div','hint',g.desc));
  const note=el('div','hint');
  const defs=g.presets.map(p=>({label:p.label,desc:p.desc,values:p.values,
    selected:()=>sel[g.id]===p.id,
    onPick:()=>{applyPreset(g,p);note.textContent='اخترت: '+p.label;}}));
  const host=el('div');app.append(host);
  mountPreview(host,defs,g.sample,baseAns(g),'LLVM');
  const cur=g.presets.find(p=>p.id===sel[g.id]);
  note.textContent=cur?('اخترت: '+cur.label):'لسه مختارتش — لو كمّلت من غير اختيار هتتطبق قيم LLVM.';
  const opts=visOpts(g),box=el('div','qbox');
  if(opts.length){
    box.append(el('h3','','هل فيه فرق بين الحاجات اللي في المجموعة دي؟'));
    box.append(el('div','hint','لو لأ: كل الـ options في المجموعة هتمشي زي الاختيار اللي فوق. لو آه: هنفتح لك الـ options ('+opts.length+') واحد واحد وتعدّل اللي مختلف.'));
  }
  box.append(note);
  const nav=el('div','nav');
  const prev=el('button','sec','→ السابق');prev.onclick=()=>{gi--;mode='general';render();};
  const no=el('button','',opts.length?'لأ، كلهم زي بعض — كمّل ←':'التالي ←');no.onclick=nextGroup;
  nav.append(prev,no);
  if(opts.length){const yes=el('button','sec','آه، فيه فرق — ادخل وعدّل');yes.onclick=()=>{mode='drill';oi=0;render();};nav.append(yes);}
  const sk=el('button','sec','تخطّي المجموعة (LLVM)');sk.onclick=()=>{clearGroup(g);nextGroup();};nav.append(sk);
  box.append(nav);app.append(box);window.scrollTo(0,0);
}
function nextGroup(){mode='general';oi=0;gi++;if(gi>=G.length)finish();else render();}

function renderDrill(){
  const g=G[gi],opts=visOpts(g),o=opts[oi],app=$('#app');app.innerHTML='';setProgress();
  app.append(el('div','grp',g.title+' — تفصيل '+(oi+1)+' من '+opts.length));
  app.append(el('h2','',o.title));
  const k=el('div','key',o.key);k.dir='ltr';app.append(k);
  const det=el('details');det.append(el('summary','','الكود الأصلي قبل التنسيق (اضغط لعرضه)'));
  det.append(el('pre','code',info.samples[o.sample]));app.append(det);
  const note=el('span','hint',ans[o.key]!==undefined?('اخترت: '+ans[o.key]):'سايبه زي ما هو (من اختيار المجموعة)');
  const defs=o.choices.map(c=>({label:lab(c),values:{[o.key]:c.v},
    selected:()=>ans[o.key]===c.v,
    onPick:()=>{ans[o.key]=c.v;note.textContent='اخترت: '+lab(c);}}));
  const host=el('div');app.append(host);
  mountPreview(host,defs,o.sample,ans,'قبل التعديل');
  const nav=el('div','nav');
  const prev=el('button','sec','→ السابق');prev.onclick=()=>{if(oi>0)oi--;else mode='general';render();};
  const last=oi+1>=opts.length;
  const next=el('button','',last?'خلصت المجموعة ✓':'التالي ←');next.onclick=()=>{if(last)nextGroup();else{oi++;render();}};
  nav.append(prev,next);
  if(!last){const done=el('button','sec','خلصت المجموعة ✓ (سيب الباقي)');done.onclick=nextGroup;nav.append(done);}
  nav.append(note);app.append(nav);window.scrollTo(0,0);
}

async function finish(){
  const app=$('#app');app.innerHTML='جاري توليد الملف والتحقق منه...';$('#pb').style.width='100%';
  const r=await api('/api/finish',{answers:ans});
  app.innerHTML='';
  if(!r.ok){app.append(el('h2','bd','حصل خطأ'));app.append(el('pre','code',r.error));return;}
  app.append(el('h2','','ملف .clang-format النهائي'));
  const ta=el('textarea');ta.value=r.text;ta.readOnly=true;ta.dir='ltr';app.append(ta);
  const nav=el('div','nav');
  const cp=el('button','','📋 نسخ');
  cp.onclick=async()=>{try{await navigator.clipboard.writeText(r.text);}catch(e){ta.select();document.execCommand('copy');}cp.textContent='✓ اتنسخ';setTimeout(()=>cp.textContent='📋 نسخ',1500);};
  nav.append(cp);app.append(nav);
  app.append(el('div','lbl','فولدر الحفظ (هيتكتب فيه ملف اسمه .clang-format، ولو موجود بياخد نسخة .bak):'));
  const dir=el('input');dir.type='text';dir.value=info.cwd;app.append(dir);
  const nav2=el('div','nav');const sv=el('button','','💾 حفظ كملف .clang-format');
  const msg=el('span','hint','');
  sv.onclick=async()=>{const s=await api('/api/save',{text:r.text,dir:dir.value});msg.textContent=s.ok?('اتحفظ في: '+s.path):('خطأ: '+s.error);msg.className=s.ok?'ok':'bd';};
  const back=el('button','sec','← رجوع للأسئلة');back.onclick=()=>{gi=G.length-1;mode='general';render();};
  nav2.append(sv,back,msg);app.append(nav2);
  app.append(el('h3','','تقرير التحقق'));
  const ul=el('ul','rep');
  const li=(t,c)=>{ul.append(el('li',c,t));};
  li('عدد الـ options المكتوبة صراحةً في الملف: '+r.total,'ok');
  li('الملف بدون BasedOnStyle ✔','ok');
  li('ثابت من غير أسئلة: مسافات بس (UseTab=Never) وكل الإزاحات = 4 ✔','ok');
  li(r.mismatch.length?('❌ اختلاف في التنسيق مع الأمثلة: '+r.mismatch.join(', ')):'الملف النهائي بيدّي نفس تنسيق إعداداتك بالظبط على كل الأمثلة ✔',r.mismatch.length?'bd':'ok');
  li(r.absent.length?('❌ options ناقصة: '+r.absent.join(', ')):'كل options إصدارك موجودة في الملف ✔',r.absent.length?'bd':'ok');
  if(info.missing.length)li('options مش موجودة في إصدارك واتخطّت: '+info.missing.join(', '));
  const untouched=G.filter(g=>![...gkeys(g)].some(k=>ans[k]!==undefined)).map(g=>g.title);
  if(untouched.length)li('مجموعات اتطبّقت عليها قيم LLVM: '+untouched.join(' | '));
  if(r.not_asked.length)li('options مسألتش عنها (قيمة LLVM، مكتوبة في الملف): '+r.not_asked.join(', '));
  app.append(ul);
}
init();
</script></body></html>'''


def main():
    global DUMP, ORDER
    try:
        rc, ver, err = run(["--version"])
    except FileNotFoundError:
        print("مش لاقي clang-format في الـ PATH. اتأكد إن الأمر clang-format --version شغّال.")
        sys.exit(1)
    rc, out, err = run(["--style=LLVM", "--dump-config", "--assume-filename=a.cpp"])
    if rc != 0:
        print("فشل dump-config:\n" + err)
        sys.exit(1)
    DUMP, ORDER = parse_dump(out)
    print(ver.strip())
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = "http://127.0.0.1:%d/" % srv.server_address[1]
    print("البرنامج شغّال على:", url, "\n(وقّفه بزرار Stop في VS Code أو Ctrl+C)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()