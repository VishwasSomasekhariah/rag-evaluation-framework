"""
Generates final RAG evaluation JSON from hardcoded scoring decisions.
All scores are based on Claude semantic judgment of retriever responses
against ground truth, done manually by reading scoring_data_extractor output.
"""
import json
import os
import sys

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

EXP_FILES = {
    "1": os.path.join(DATA_DIR, "comparative_analysis_pageindex_vector.json"),
    "2": os.path.join(DATA_DIR, "comparative_analysis_pageindex_vector_and_graph.json"),
}
GT_FILE = os.path.join(DATA_DIR, "ground_truth.json")
RESULT_FIELD_MAP = {
    "pi":  "pageindex_ai_response",
    "vec": "vector_ai_response",
    "cpg": "cpg_ai_response",
    "hyb": "hybrid_ai_response",
}
SKIP_PHRASES = [
    "no relevant documentation found",
    "quota exceeded", "ratelimiterror", "error synthesizing",
]

def load_raw(exp):
    with open(EXP_FILES[exp]) as f:
        raw = json.load(f)
    results = raw["results"]
    with open(GT_FILE) as f:
        gt_map = {g["query_id"]: g for g in json.load(f)}
    return results, gt_map

def keyword_passed(response, keys):
    if not response:
        return False
    if isinstance(keys, str):
        try:
            keys = json.loads(keys)
        except Exception:
            keys = [keys]
    r = response.lower()
    return all(k.lower() in r for k in keys)

def is_skip(response):
    if not response:
        return True, "empty response"
    for p in SKIP_PHRASES:
        if p in response.lower():
            return True, response[:120]
    return False, None

# ─────────────────────────────────────────────────────────────────────────────
# HARDCODED SCORING DECISIONS
# Format: scenario_id -> (score, reason)
# Scores based on Claude semantic judgment
# ─────────────────────────────────────────────────────────────────────────────

# EXP1 PI
EXP1_PI = {
  "T001":(0.85,"Covers all main components but TestAliases not explicitly mentioned"),
  "T002":(0.90,"Correctly identifies Factory and Observer/Strategy patterns with all classes"),
  "T003":(0.85,"Thorough dependency graph; TestAliases dependency absent"),
  "T004":(0.85,"Complete class hierarchy shown; TestAliases not covered"),
  "T005":(0.80,"Good cyclomatic complexity table for most methods; TestMethod absent"),
  "F001":(0.93,"Accurate step-by-step business logic covering all key classes"),
  "F002":(0.93,"Detailed data flow trace from Program.Main through all workers"),
  "F003":(0.93,"Correctly explains INotifier callback pattern with all participants"),
  "F004":(0.92,"Accurate WorkerFactory description with creation details"),
  "F005":(0.92,"Correct notification architecture using Observer/DI pattern"),
  "T038":(0.95,"Exact method signature correctly provided"),
  "T039":(0.92,"Correctly lists WorkerA, WorkerB, WorkerC with instantiation details"),
  "T040":(0.50,"States only HelloWorldApp root namespace; misses HelloWorldApp.Utilities"),
  "T041":(0.95,"Exact FormatMessage signature correctly provided"),
  "T042":(0.90,"Correctly identifies INotifier as implemented interface"),
  "T043":(0.95,"Correct interpolated return statement"),
  "T044":(0.95,"Exact notification message correctly quoted"),
  "T045":(0.95,"Both FormatMessage parameters correctly identified"),
  "T046":(0.95,"Correct second parameter text identified"),
  "T047":(0.45,"Describes program flow but does not state exact completion message"),
  "T048":(0.93,"Correct startup message"),
  "T049":(0.93,"Correct: 1 method, void Process()"),
  "T050":(0.93,"Correct: 1 method, void Notify(string message)"),
  "T051":(0.93,"Correct field declaration: private readonly INotifier _notifier"),
  "T052":(0.93,"Correctly names all three IWorker implementors"),
  "T053":(0.95,"Correctly states net9.0"),
  "T054":(0.95,"Correctly states Exe"),
  "T056":(0.80,"Correct namespace but does not mention Utilities subdirectory"),
  "T057":(0.95,"Correct: worker.Process()"),
  "T058":(0.85,"Identifies FormatMessage; uses incorrect qualifier (HelloWorldApp.Helper)"),
  "T059":(0.95,"Correct: manager.Run()"),
  "T060":(0.85,"Correct method identified; indirect description of output"),
  "T061":(0.93,"Correct: 1 parameter"),
  "T062":(0.95,"Exact constructor signature"),
  "T063":(0.93,"All three workers confirmed with identical pattern"),
  "T064":(0.95,"Correct: public access modifier"),
  "T065":(0.95,"Correct: 0 private fields"),
  "T066":(0.95,"Correct: single using System statement"),
  "T067":(0.85,"Mentions all three files; alias usage for TestAliases noted"),
  "T068":(0.95,"Correct: first using statement is using System"),
  "T069":(0.93,"Correct: 1 using statement"),
  "T070":(0.90,"Correctly identifies Manager, Program, TestAliases as explicit importers"),
  "T071":(0.85,"Correctly states no WATCHER TEST comments in file"),
  "T072":(0.95,"Correct: 0 comment lines"),
  "T073":(0.90,"Correctly states no Redis-related comments"),
  "T075":(0.85,"Correctly indicates file has no comments"),
  "T076":(0.45,"Only identifies WorkerFactory; misses Helper as public static class"),
  "T077":(0.90,"Correctly identifies both Helper.FormatMessage and Manager.Notify"),
  "T078":(0.70,"Reports 6 methods; correct count is 7 (TestAliases.TestMethod missing)"),
  "T079":(0.93,"Correctly lists WorkerA, WorkerB, WorkerC as readonly users"),
  "T080":(0.95,"Correct: underscore-prefixed camelCase convention"),
  "T081":(0.90,"Correct: Microsoft.NET.Sdk"),
  "T082":(0.93,"Correct: ImplicitUsings enabled"),
  "T083":(0.95,"Correct: HelloWorldApp"),
  "T084":(0.95,"Correct: 4 properties with all four listed"),
  "T086":(0.95,"Correct: 0 assignment statements"),
  "T087":(0.95,"Correct: msg variable"),
  "T088":(0.93,"Correct: Manager.Run contains the foreach loop"),
  "T089":(0.80,"Correctly identifies 3 explicit method calls; implicit calls not addressed"),
}

# EXP1 VEC
EXP1_VEC = {
  "T001":(0.92,"Comprehensive architecture with all components including TestAliases"),
  "T002":(0.90,"Good design pattern coverage with key classes"),
  "T003":(0.90,"Complete dependency graph covering all components"),
  "T004":(0.80,"Good hierarchy; does not explicitly list TestAliases as independent class"),
  "T005":(0.75,"Lists key methods but incomplete on cyclomatic complexity for all methods"),
  "F001":(0.88,"Good business logic overview covering most key components"),
  "F002":(0.88,"Good data flow covering main participants"),
  "F003":(0.90,"Accurate INotifier callback mechanism"),
  "F004":(0.92,"Correct WorkerFactory with creation pattern"),
  "F005":(0.90,"Correct notification system description"),
  "T038":(0.95,"Exact method signature"),
  "T039":(0.92,"Correct three classes"),
  "T040":(0.40,"States all classes use HelloWorldApp; misses HelloWorldApp.Utilities sub-namespace"),
  "T041":(0.95,"Exact signature"),
  "T042":(0.90,"Correctly identifies INotifier"),
  "T043":(0.95,"Correct return statement"),
  "T044":(0.95,"Correct message"),
  "T045":(0.95,"Correct parameters"),
  "T046":(0.95,"Correct text"),
  "T047":(0.95,"Correctly quotes exact completion message"),
  "T048":(0.95,"Correct startup message"),
  "T049":(0.93,"Correct"),
  "T050":(0.93,"Correct"),
  "T051":(0.93,"Correct field declaration"),
  "T052":(0.93,"Correct three classes"),
  "T053":(0.05,"Unable to determine; correct answer is net9.0"),
  "T054":(0.05,"Unable to determine; correct answer is Exe"),
  "T055":(0.90,"Correctly states 9 .cs files with all names listed"),
  "T056":(0.90,"Correct namespace"),
  "T057":(0.95,"Correct: worker.Process()"),
  "T058":(0.85,"Correct method and path identified"),
  "T059":(0.95,"Correct: manager.Run()"),
  "T060":(0.92,"Correct method identified"),
  "T061":(0.93,"Correct: 1 parameter"),
  "T062":(0.95,"Exact signature"),
  "T063":(0.93,"All three workers confirmed identical"),
  "T064":(0.95,"Correct: public"),
  "T065":(0.95,"Correct: 0 private fields"),
  "T066":(0.10,"Unable to determine; correct is single using System statement"),
  "T067":(0.30,"Only identifies TestAliases; misses Manager.cs and WorkerFactory.cs"),
  "T068":(0.10,"Unable to determine; correct is using System"),
  "T069":(0.10,"Unable to determine; correct is 1 using statement"),
  "T070":(0.10,"Incorrectly states no files explicitly import System namespace"),
  "T071":(0.30,"Cannot determine; correct answer is no such comments exist"),
  "T072":(0.93,"Correct: 0 comment lines"),
  "T073":(0.93,"Correct: no Redis comments"),
  "T074":(0.90,"Correctly states no timestamp comments after thorough search"),
  "T075":(0.20,"Unable to determine; correct is file has no comments at all"),
  "T076":(0.95,"Correctly identifies both Helper and WorkerFactory as public static"),
  "T077":(0.40,"Only finds Helper.FormatMessage; misses Manager.Notify"),
  "T078":(0.95,"Correctly identifies 7 methods including TestAliases.TestMethod"),
  "T079":(0.93,"Correct three classes"),
  "T080":(0.93,"Correct underscore naming pattern"),
  "T081":(0.05,"Unable to determine; correct is Microsoft.NET.Sdk"),
  "T082":(0.93,"Correct: enabled"),
  "T083":(0.05,"Unable to determine; correct is HelloWorldApp"),
  "T084":(0.10,"Unable to determine; correct is 4 properties"),
  "T086":(0.95,"Correct: 0 assignment statements"),
  "T087":(0.95,"Correct: msg variable"),
  "T088":(0.93,"Correct: Manager.Run"),
  "T089":(0.90,"Correct: 3 explicit method calls"),
}

# EXP1 HYB
EXP1_HYB = {
  "T001":(0.92,"Comprehensive architecture with all components"),
  "T002":(0.90,"Good design pattern coverage"),
  "T003":(0.90,"Complete dependency coverage"),
  "T004":(0.80,"Good hierarchy; TestAliases not prominently listed"),
  "T005":(0.75,"Most methods covered with complexity estimates"),
  "F001":(0.88,"Good business logic coverage"),
  "F002":(0.88,"Good data flow"),
  "F003":(0.90,"Accurate INotifier callback mechanism"),
  "F004":(0.92,"Correct WorkerFactory"),
  "F005":(0.90,"Correct notification system"),
  "T038":(0.95,"Exact method signature"),
  "T039":(0.92,"Correct three classes"),
  "T040":(0.40,"Misses HelloWorldApp.Utilities namespace; only states HelloWorldApp"),
  "T041":(0.95,"Exact signature"),
  "T042":(0.90,"Correct: INotifier"),
  "T043":(0.95,"Correct return statement"),
  "T044":(0.95,"Correct message"),
  "T045":(0.95,"Correct parameters"),
  "T046":(0.95,"Correct text"),
  "T047":(0.95,"Correctly quotes exact completion message"),
  "T048":(0.95,"Correct startup message"),
  "T049":(0.93,"Correct"),
  "T050":(0.93,"Correct"),
  "T051":(0.93,"Correct field declaration"),
  "T052":(0.93,"Correct"),
  "T053":(0.05,"Unable to determine; correct is net9.0"),
  "T054":(0.95,"Correctly states Exe"),
  "T055":(0.90,"Correctly states 9 files"),
  "T056":(0.90,"Correct namespace"),
  "T057":(0.95,"Correct: worker.Process()"),
  "T058":(0.85,"Correct method identified"),
  "T059":(0.95,"Correct: manager.Run()"),
  "T060":(0.92,"Correct method identified"),
  "T061":(0.93,"Correct: 1 parameter"),
  "T062":(0.95,"Exact signature"),
  "T063":(0.93,"All three workers confirmed"),
  "T064":(0.95,"Correct: public"),
  "T065":(0.95,"Correct: 0 private fields"),
  "T066":(0.93,"Correctly states single using System statement"),
  "T067":(0.90,"Correctly identifies 3 files including TestAliases alias usage"),
  "T068":(0.10,"Unable to determine; correct is using System"),
  "T069":(0.95,"Correctly states 1 using statement"),
  "T070":(0.10,"Incorrectly states no explicit System imports exist"),
  "T071":(0.30,"Cannot determine; correct is no such comments exist"),
  "T072":(0.93,"Correct: 0 comment lines"),
  "T073":(0.93,"Correct: no Redis comments"),
  "T074":(0.65,"Correct conclusion (no timestamp comments) but based on partial search"),
  "T075":(0.20,"Unable to determine; correct is file has no comments"),
  "T076":(0.95,"Correctly identifies both WorkerFactory and Helper"),
  "T077":(0.92,"Correctly identifies both Helper.FormatMessage and Manager.Notify"),
  "T078":(0.95,"Correctly identifies 7 methods"),
  "T079":(0.93,"Correct three classes"),
  "T080":(0.93,"Correct naming pattern"),
  "T081":(0.90,"Correct: Microsoft.NET.Sdk"),
  "T082":(0.93,"Correct: enabled"),
  "T083":(0.05,"Unable to determine; correct is HelloWorldApp"),
  "T084":(0.10,"Unable to determine; correct is 4 properties"),
  "T086":(0.95,"Correct: 0 assignment statements"),
  "T087":(0.95,"Correct: msg variable"),
  "T088":(0.93,"Correct: Manager.Run"),
  "T089":(0.90,"Correct: 3 explicit method calls"),
}

# EXP2 PI (same as EXP1 PI except T047 now correct)
EXP2_PI = dict(EXP1_PI)
EXP2_PI["T047"] = (0.95, "Correctly states exact message: All work completed. Press any key to exit.")

# EXP2 VEC
EXP2_VEC = {
  "T001":(0.92,"Comprehensive architecture with all components"),
  "T002":(0.90,"Good design patterns"),
  "T003":(0.90,"Complete dependencies"),
  "T004":(0.80,"Good hierarchy; TestAliases coverage indirect"),
  "T005":(0.75,"Key methods listed; cyclomatic complexity incomplete"),
  "F001":(0.88,"Good business logic"),
  "F002":(0.88,"Good data flow"),
  "F003":(0.90,"Accurate INotifier callback mechanism"),
  "F004":(0.92,"Correct WorkerFactory"),
  "F005":(0.88,"Good notification description; minor coverage gap"),
  "T038":(0.95,"Exact signature"),
  "T039":(0.92,"Correct three classes"),
  "T040":(0.40,"States all use HelloWorldApp; misses HelloWorldApp.Utilities"),
  "T041":(0.95,"Exact signature"),
  "T042":(0.90,"Correct: INotifier"),
  "T043":(0.95,"Correct return statement"),
  "T044":(0.95,"Correct message"),
  "T045":(0.95,"Correct parameters"),
  "T046":(0.95,"Correct text"),
  "T047":(0.95,"Correctly quotes exact completion message"),
  "T048":(0.95,"Correct startup message"),
  "T049":(0.93,"Correct"),
  "T050":(0.93,"Correct"),
  "T051":(0.93,"Correct field declaration"),
  "T052":(0.93,"Correct"),
  "T053":(0.05,"Unable to determine; correct is net9.0"),
  "T054":(0.05,"Unable to determine; correct is Exe"),
  "T055":(0.10,"Unable to determine; correct is 9 .cs files"),
  "T056":(0.90,"Correct namespace"),
  "T057":(0.95,"Correct: worker.Process()"),
  "T058":(0.88,"Correctly states Utilities.Helper.FormatMessage"),
  "T059":(0.95,"Correct: manager.Run()"),
  "T060":(0.92,"Correct method"),
  "T061":(0.93,"Correct: 1 parameter"),
  "T062":(0.95,"Exact signature"),
  "T063":(0.93,"All three workers confirmed"),
  "T064":(0.95,"Correct: public"),
  "T065":(0.95,"Correct: 0 private fields"),
  "T066":(0.15,"Unable to confirm; lists incorrect candidates including using static System.Console"),
  "T067":(0.80,"Identifies 3 files but hedged; TestAliases alias usage noted"),
  "T068":(0.10,"Unable to determine; correct is using System"),
  "T069":(0.10,"Unable to determine; correct is 1 using statement"),
  "T070":(0.55,"Identifies Program.cs and Manager.cs but misses TestAliases"),
  "T071":(0.60,"States no WATCHER TEST comment found; hedged but directionally correct"),
  "T072":(0.93,"Correct: 0 comment lines"),
  "T073":(0.93,"Correct: no Redis comments"),
  "T074":(0.90,"Correctly states no timestamp comments after thorough search"),
  "T075":(0.20,"Unable to determine; correct is file has no comments"),
  "T076":(0.95,"Correctly identifies both Helper and WorkerFactory"),
  "T077":(0.30,"Analysis incomplete; only 50% confidence; only Helper.FormatMessage found"),
  "T078":(0.70,"Reports 6 methods; correct is 7 (TestAliases.TestMethod using static import missing)"),
  "T079":(0.93,"Correct three classes"),
  "T080":(0.93,"Correct naming pattern"),
  "T081":(0.10,"Unable to determine; correct is Microsoft.NET.Sdk"),
  "T082":(0.05,"Unable to determine; correct is ImplicitUsings enabled"),
  "T083":(0.90,"Correctly states HelloWorldApp"),
  "T084":(0.10,"Unable to determine; correct is 4 properties"),
  "T086":(0.95,"Correct: 0 assignment statements"),
  "T087":(0.95,"Correct: msg variable"),
  "T088":(0.93,"Correct: Manager.Run"),
  "T089":(0.90,"Correct: 3 explicit method calls"),
}

# EXP2 CPG
EXP2_CPG = {
  "T001":(0.92,"Very detailed architecture with file paths and all 10 types"),
  "T002":(0.90,"Good design patterns with Factory, Strategy, Observer identified"),
  "T003":(0.92,"Comprehensive dependency graph with file paths for all 10 types"),
  "T004":(0.92,"Complete class hierarchy with all 10 types across 2 namespaces"),
  "T005":(0.80,"Lists all 14 functions with complexity; key component names slightly different"),
  "F001":(0.93,"Accurate observer/callback business logic with all participants"),
  # F002, F003 are SKIP
  "F004":(0.75,"Describes WorkerFactory well but does not name Manager, WorkerA, WorkerB, WorkerC"),
  "F005":(0.92,"Correct notification system with all key participants"),
  "T038":(0.95,"Exact method signature with file path"),
  "T039":(0.93,"Correct three classes with file paths"),
  "T040":(0.90,"Correctly states two namespaces: HelloWorldApp and HelloWorldApp.Utilities"),
  "T041":(0.95,"Exact signature"),
  "T042":(0.95,"Correct: INotifier, with class declaration confirmed"),
  "T043":(0.95,"Correct return statement"),
  "T044":(0.95,"Correct message with file path reference"),
  "T045":(0.95,"Both parameters correctly identified with source file reference"),
  "T046":(0.95,"Correct text with file reference"),
  "T047":(0.95,"Correct message with line number reference"),
  "T048":(0.95,"Correct startup message"),
  "T049":(0.95,"Correct: 1 method with file path"),
  "T050":(0.95,"Correct: 1 method with file path"),
  "T051":(0.95,"Correct field declaration with file path"),
  "T052":(0.95,"Correct three classes with file paths"),
  "T053":(0.95,"Correctly states net9.0 with project file path"),
  "T054":(0.95,"Correctly states Exe"),
  "T055":(0.95,"Correctly states 9 files with all file paths listed"),
  "T056":(0.95,"Correct namespace with file path reference"),
  "T057":(0.95,"Correct: worker.Process() with file/line reference"),
  "T058":(0.88,"Correctly states Utilities.Helper.FormatMessage call site"),
  "T059":(0.95,"Correct: manager.Run() with line number"),
  "T060":(0.90,"Correct method identified with path"),
  "T061":(0.93,"Correct: 1 parameter"),
  "T062":(0.95,"Exact signature"),
  "T063":(0.93,"All three workers confirmed identical with file references"),
  "T064":(0.95,"Correct: public, across all three workers"),
  "T065":(0.95,"Correct: 0 private fields, with variable analysis"),
  "T066":(0.95,"Correct: exactly one using System statement"),
  "T067":(0.93,"Correctly identifies Manager.cs, TestAliases.cs, WorkerFactory.cs"),
  "T068":(0.95,"Correct: first using is System, with both using statements listed"),
  "T069":(0.95,"Correct: 1 using statement"),
  "T070":(0.95,"Correctly identifies Program.cs, Manager.cs, TestAliases.cs with file paths"),
  "T071":(0.95,"Confirms no such comment after exhaustive graph search"),
  "T072":(0.30,"Graph schema does not capture comments; refuses to answer; GT is 0"),
  "T073":(0.95,"Correctly confirms no Redis comments with thorough explanation"),
  "T074":(0.90,"Correctly states no timestamp comments across all 10 source files"),
  "T075":(0.30,"Graph schema does not capture comments; refuses to answer; GT is no comments"),
  "T076":(0.95,"Correctly identifies WorkerFactory and Helper with file paths"),
  "T077":(0.40,"Only finds Manager.Notify via graph; misses Helper.FormatMessage"),
  "T078":(0.65,"Reports 6 methods; correct is 7; TestAliases.TestMethod using static import missed"),
  "T079":(0.93,"Correctly identifies WorkerA, WorkerB, WorkerC with field details"),
  "T080":(0.93,"Correct: underscore-prefixed camelCase"),
  "T081":(0.65,"Hedges on SDK value; likely Microsoft.NET.Sdk stated but not confirmed"),
  "T082":(0.93,"Correct: ImplicitUsings enabled"),
  "T083":(0.93,"Correct: HelloWorldApp"),
  "T084":(0.40,"Reports 6 node attributes rather than 4 project properties; incorrect framing"),
  "T086":(0.95,"Correct: 0 assignment statements"),
  "T087":(0.95,"Correct: msg variable with line reference"),
  "T088":(0.95,"Correct: Manager.Run with structure explanation"),
  "T089":(0.40,"Reports 2 method calls; correct is 3 explicit (Console.WriteLine missed)"),
}

# EXP2 HYB
EXP2_HYB = {
  "T001":(0.88,"Good architecture with 4 logical layers and 10 source files; TestAliases indirect"),
  "T002":(0.92,"Comprehensive patterns including Factory, Observer, Strategy, DI, Mediator"),
  "T003":(0.92,"Complete 10-type dependency structure across 2 namespaces"),
  "T004":(0.93,"Complete hierarchy with 10 types across 2 namespaces, flat single-level"),
  "T005":(0.80,"Lists 14 functions with complexity; key component names slightly different"),
  "F001":(0.93,"Accurate synchronous fan-out/fan-in pattern with all participants"),
  "F002":(0.93,"Complete bidirectional data flow trace with all participants"),
  "F003":(0.93,"Correct INotifier callback pattern with all workers"),
  "F004":(0.92,"Correct WorkerFactory with creation pattern and all workers"),
  "F005":(0.92,"Correct notification system with all key participants"),
  "T038":(0.95,"Exact signature with file reference"),
  "T039":(0.93,"Correct three classes with instantiation details"),
  "T040":(0.93,"Correctly states two namespaces: HelloWorldApp and HelloWorldApp.Utilities"),
  "T041":(0.95,"Exact signature"),
  "T042":(0.90,"Correct: INotifier"),
  "T043":(0.95,"Correct return statement"),
  "T044":(0.95,"Correct message"),
  "T045":(0.95,"Correct parameters"),
  "T046":(0.95,"Correct text"),
  "T047":(0.95,"Correct completion message"),
  "T048":(0.95,"Correct startup message"),
  "T049":(0.93,"Correct: 1 method"),
  "T050":(0.93,"Correct: 1 method"),
  "T051":(0.93,"Correct field declaration"),
  "T052":(0.93,"Correct three classes"),
  "T053":(0.95,"Correct: net9.0"),
  "T054":(0.95,"Correct: Exe"),
  "T055":(0.95,"Correctly lists all 9 .cs files with names"),
  "T056":(0.93,"Correct: HelloWorldApp.Utilities"),
  "T057":(0.95,"Correct: worker.Process()"),
  "T058":(0.88,"Correct: Utilities.Helper.FormatMessage"),
  "T059":(0.95,"Correct: manager.Run()"),
  "T060":(0.90,"Correct method identified"),
  "T061":(0.93,"Correct: 1 parameter"),
  "T062":(0.95,"Exact signature"),
  "T063":(0.93,"All three workers confirmed identical"),
  "T064":(0.95,"Correct: public"),
  "T065":(0.95,"Correct: 0 private fields"),
  "T066":(0.95,"Correct: single using System"),
  "T067":(0.93,"Correctly identifies Manager.cs, TestAliases.cs, WorkerFactory.cs"),
  "T068":(0.95,"Correct: using System"),
  "T069":(0.95,"Correct: 1 using statement"),
  "T070":(0.95,"Correctly identifies all three files: Program.cs, Manager.cs, TestAliases.cs"),
  "T071":(0.95,"All three retrieval sources unanimously confirm no such comments"),
  "T072":(0.95,"Correct: 0 comment lines confirmed by all sources"),
  "T073":(0.93,"Correct: no Redis comments with thorough explanation"),
  "T074":(0.93,"Correct: no timestamp comments in any of 10 files"),
  "T075":(0.90,"Correct: WorkerA.cs has no comment lines confirmed by all sources"),
  "T076":(0.95,"Correctly identifies WorkerFactory and Helper"),
  "T077":(0.30,"Based on CPG only finds Manager.Notify; misses Helper.FormatMessage"),
  "T078":(0.65,"Reports 6 methods; correct is 7 (TestAliases.TestMethod with static import)"),
  "T079":(0.93,"Correct three classes"),
  "T080":(0.93,"Correct: underscore-prefixed camelCase"),
  "T081":(0.93,"Correct: Microsoft.NET.Sdk"),
  "T082":(0.95,"Correct: ImplicitUsings enabled"),
  "T083":(0.95,"Correct: HelloWorldApp"),
  "T084":(0.95,"Correct: 4 properties with all four named"),
  "T086":(0.95,"Correct: 0 assignment statements"),
  "T087":(0.95,"Correct: msg variable with line reference"),
  "T088":(0.95,"Correct: Manager.Run with foreach detail"),
  "T089":(0.90,"Correct: 3 method calls; acknowledges CPG reports 2 outgoing"),
}

SCORING = {
    "1": {"pi": EXP1_PI, "vec": EXP1_VEC, "hyb": EXP1_HYB},
    "2": {"pi": EXP2_PI, "vec": EXP2_VEC, "cpg": EXP2_CPG, "hyb": EXP2_HYB},
}
RETRIEVERS = {"1": ["pi", "vec", "hyb"], "2": ["pi", "vec", "cpg", "hyb"]}


def build_output():
    output = {"experiments": {}, "divergences": []}

    for exp in ["1", "2"]:
        results, gt_map = load_raw(exp)
        exp_label = f"exp{exp}"
        output["experiments"][exp_label] = {"retrievers": {}}

        for ret in RETRIEVERS[exp]:
            scenarios_out = []
            total = pass_count = fail_count = skip_count = 0
            scoring = SCORING[exp][ret]

            for result in results:
                sid = result["query_id"]
                gt = gt_map[sid]
                keys = gt["key_components_identified"]
                resp = result.get(RESULT_FIELD_MAP[ret])
                skip, skip_reason = is_skip(resp)
                total += 1

                if skip:
                    skip_count += 1
                    scenarios_out.append({
                        "scenario_id": sid,
                        "score": None,
                        "verdict": "skip",
                        "reason": skip_reason or "empty response",
                        "keyword_passed": False,
                    })
                    continue

                kw = keyword_passed(resp, keys)
                sc, reason = scoring.get(sid, (0.0, "Not scored"))
                verdict = "pass" if sc >= 0.6 else "fail"
                if verdict == "pass":
                    pass_count += 1
                else:
                    fail_count += 1

                rec = {
                    "scenario_id": sid,
                    "score": sc,
                    "verdict": verdict,
                    "reason": reason,
                    "keyword_passed": kw,
                }
                scenarios_out.append(rec)

                # Track divergences
                kw_verdict = "pass" if kw else "fail"
                if kw_verdict != verdict:
                    output["divergences"].append({
                        "experiment": exp_label,
                        "retriever": ret,
                        "scenario_id": sid,
                        "llm_verdict": verdict,
                        "llm_score": sc,
                        "keyword_verdict": kw_verdict,
                        "keyword_passed": kw,
                        "note": (
                            "keyword passed but LLM failed (keyword appears in error text)"
                            if kw and verdict == "fail"
                            else "LLM passed but keyword check failed (multi-word key phrase mismatch)"
                        ),
                    })

            scored = total - skip_count
            pass_rate = round(pass_count / scored, 3) if scored > 0 else 0.0

            output["experiments"][exp_label]["retrievers"][ret] = {
                "scenarios": scenarios_out,
                "summary": {
                    "total": total,
                    "pass": pass_count,
                    "fail": fail_count,
                    "skip": skip_count,
                    "pass_rate": pass_rate,
                },
            }

    return output


if __name__ == "__main__":
    out = build_output()
    out_path = os.path.join(DATA_DIR, "retriever_evaluation_results.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Written to {out_path}")
    # Print summary table
    print("\n=== SUMMARY ===")
    print(f"{'Experiment':<10} {'Retriever':<10} {'Total':<8} {'Pass':<8} {'Fail':<8} {'Skip':<8} {'Pass Rate'}")
    print("-" * 65)
    for exp, exp_data in out["experiments"].items():
        for ret, ret_data in exp_data["retrievers"].items():
            s = ret_data["summary"]
            print(f"{exp:<10} {ret:<10} {s['total']:<8} {s['pass']:<8} {s['fail']:<8} {s['skip']:<8} {s['pass_rate']:.1%}")
    print(f"\nTotal divergences: {len(out['divergences'])}")
