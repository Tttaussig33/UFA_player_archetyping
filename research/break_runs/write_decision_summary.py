"""Build the coaching findings report; optionally export a shareable Word copy."""
import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
r = json.loads((HERE/"descriptive_results.json").read_text())
names = {(int(x["Year"]),x["TeamID"]):x["FullName"] for x in csv.DictReader((REPO/"data/database-exports/2026-10-12/teams.csv").open())}


def pct(x):
    return "Unknown" if x is None else f"{100*x:.1f}%"


def mdtable(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "|" + "|".join(["---"]*len(headers))+"|"] + ["| " + " | ".join(map(str,row))+" |" for row in rows])


stages = [[f"{x['prior_breaks']} → {x['prior_breaks']+1}",f"{x['breaks']}/{x['n']}",pct(x["broken_rate"]),
           f"{pct(x['ci95_rate'][0])}–{pct(x['ci95_rate'][1])}"] for x in r["stages_no_timeout"]]
subrows = []
for k in [1,2]:
    n = next(x["lineup_known_n"] for x in r["stages_no_timeout"] if x["prior_breaks"]==k)
    for x in r["substitutions_by_stage"]:
        if x["prior_breaks"]==k and x["sub_group"]!="Unknown":
            subrows.append([str(k),x["sub_group"],str(x["n"]),pct(x["n"]/n),f"{x['breaks']}/{x['n']} ({pct(x['broken_rate'])})"])
teamrows=[]
for x in sorted(r["team_baselines_and_choices"],key=lambda x:names[(x["season"],x["team"]) ]):
    b,p=x["baseline"],x["post_break"]
    teamrows.append([names[(x["season"],x["team"])],f"{b['breaks']}/{b['n']} ({pct(b['broken_rate'])})",
                     str(p["lineup_known_n"]),pct(p["same_seven_rate"]),pct(p["all_seven_changed_n"]/p["lineup_known_n"]) if p["lineup_known_n"] else "Unknown"])
workrows=[]
for band in ["0-10","11-20","21+"]:
    z=[x for x in r["workload_tables"]["prior_total_throws"] if x["prior_total_throws_band"]==band]
    n=sum(x["lineup_known_n"] for x in z)
    mean=sum((x["mean_substitutions"] or 0)*x["lineup_known_n"] for x in z)/n
    workrows.append([band,str(n),f"{mean:.2f}"])

intro="After a team gets broken, who should play its next offensive point: the same seven, a few replacements, or a fresh line? The answer may depend on the situation. The immediate goal is to describe coaching choices and the outcomes that follow before fitting a model."
scope="This is an exploratory description of 127 audited 2026 regular-season games. Of 5,059 scored points, 4,994 have a known prior break-run stage; 65 have an ambiguous history after a data gap. Excluding current and preceding points with recorded timeout markers leaves 4,127 scored points, including 1,074 following a break."
stage_interpretation="The repeat-break rate is 36.9% after one break and 36.9% after two. Their difference is +0.03 percentage points, with a 95% whole-game bootstrap interval of -7.08 to +7.41 points. After three breaks, the estimate is 40.4%, but only 89 observations support it. Longer stages are too sparse for precise conclusions. These cohorts contain different teams, opponents and situations."
eligibility="Stage zero means a quarter opener or a point immediately following a hold. Each stage counts eligible opportunities for another break, not the fraction of all completed runs that reach that length. Stages are assigned before filtering timeouts; excluded points are never joined together. Quarters and missing points interrupt eligibility. Unscored period endings are censored. Intervals use 5,000 whole-game bootstrap resamples and are exploratory, without multiplicity adjustment."
line_note="Compare the receiving team's previous closing seven with its next opening seven. Four first-break and two second-break comparisons lack a valid lineup. A complete change does not by itself establish that a coach used the designated D-line. The raw outcome rates compare selected situations and cannot establish the best substitution policy."
work_note="Workload includes throws by both teams, resolved possessions, turnovers and recorded point duration. More total throws went with more substitutions (Spearman rho = 0.30, 1,068 known lineups). Own-team throws and opponent throws were both positively associated with changes (rho = 0.26 and 0.23). These are unadjusted associations across post-break stages."
duration_note="With two-stream-consistent game-clock duration, the mean was 3.08 substitutions after points lasting at most 30 seconds (61 known lineups) and 5.90 after points over 120 seconds (83). Duration is unavailable for 411 of the 1,074 post-break points. It is a workload proxy, not a direct fatigue measure."
role_note="A provisional role measure uses each player's starts in other games that season: at least 20 starts, with no more than 30% on receiving points, identifies a defense-leaning player. After a first break, 201/678 next lineups contained at least four such players; 94 lineups could not be classified confidently. Their 63/201 repeat-break rate (31.3%) is a descriptive proxy result, not evidence that using a D-line is superior. Exact crossover counts and sevens previously used on defense are retained separately. D1/D2 and star designations still need validation."
team_note="Ordinary broken rate counts how often a team was broken on scored offensive points without a timeout. Usable next-point comparisons counts the occasions after a break when we could compare the team's lineups across two consecutive scored points in the same quarter, with neither point containing a timeout. The last two percentages use that comparison count."
team_example="Boston example: 27 breaks occurred, but only 23 had a usable next-point comparison. Two following points contained timeouts; two breaks were the last scored point of their quarter. So 27 − 2 − 2 = 23. Boston's Same seven and Change seven percentages both use 23."
next_steps=[
    "Review separate 0→1, 1→2 and later-stage percentages, exact 0–7 substitutions, crossover counts and outcomes. Start with one or two manageable factors before a larger model.",
    "Extend the audited parser to older seasons and compare team-season habits. The database inventory contains 759 games from 2021–2025, but their raw logs were not successfully exported and audited in this pass. Current findings are 2026 only.",
    "Match each game's actual stadium, date, start time/timezone and playing window to hourly wind speed, direction and gusts. Verify field orientation before labeling upwind/downwind. Keep independently verified calm outdoor games and indoor games distinct.",
    "Verify Indianapolis venues individually. Grand Park was climate controlled, while official 2026 listings identify Kuntz Stadium. The July 11 Pittsburgh–Indianapolis run is therefore not automatically an indoor example.",
    "Compare lineup choices within similar team/opponent strength, score, quarter, wind and prior-point workloads. Preserve player identities for later questions about specific dominant players. Selection into a lineup remains a limitation of observational comparisons.",
    "Handle timeouts separately after validating caller, possession, timing and within-point substitutions. Later test whether recent breaks add information beyond context, using a state-consistent null and the Miller–Sanjurjo finite-sequence principle. Residual association alone does not establish psychological momentum."
]
sources=[
    ("Analysis", "research/break_runs/descriptive_results.json, descriptive_protocol.json and descriptive_verification.json; preserved ShownSpace schedule and UFA game-event logs."),
    ("Rules", "https://watchufa.com/sites/default/files/UFA%20Rule%20Book%202026.pdf"),
    ("Weather", "https://open-meteo.com/en/docs/historical-weather-api"),
    ("Indianapolis venues", "https://www.watchufa.tv/indianapolis-alleycats-2 and https://watchufa.com/node/8090"),
    ("Finite-sequence bias", "Miller and Sanjurjo (2018), Econometrica; https://arxiv.org/pdf/1902.01265")
]

text="# UFA break runs: coaching decisions after a break\n\nDecember 7, 2026\n\n"+intro+"\n\n"+scope
text+="\n\n## Run stages without recorded timeouts\n\n"+mdtable(["Transition","Breaks / opportunities","Next-break rate","95% game-bootstrap interval"],stages)+"\n\n"+stage_interpretation+"\n\n"+eligibility
text+="\n\n## Substitution choices and outcomes\n\n"+mdtable(["Prior breaks","Players changed","Times observed","Percentage of lineup choices","Broken again"],subrows)+"\n\n"+line_note
text+="\n\n## Previous-point workload\n\n"+mdtable(["Throws by both teams","Known lineups","Mean players changed"],workrows)+"\n\n"+work_note+"\n\n"+duration_note
text+="\n\n## Player-role proxies\n\n"+role_note
text+="\n\n## Team differences\n\n"+team_note+"\n\n"+mdtable(["Team","Ordinary broken rate","Usable next-point comparisons","Same seven","All seven changed"],teamrows)+"\n\n"+team_example
text+="\n\nOrdinary broken rates use all scored receiving points without a recorded current-point timeout. Post-break choices use the stricter current-and-previous-point timeout filter and all known run stages. These denominators differ. Season-other-game team baselines average 28.5%, 32.8%, 35.6% and 37.9% across stages 0, 1, 2 and 3 respectively: the team mix changes with run length. They are descriptive baselines, not adjusted estimates. Across 22 teams, ordinary broken rate versus unchanged-seven frequency has Pearson r = 0.18 (Spearman rho = 0.34); this small ecological comparison does not establish a policy advantage.\n"
text+="\n## Sensitivities\n\n"+mdtable(["Prior breaks","Inclusive breaks / opportunities","Inclusive rate"],[[str(x['prior_breaks']),f"{x['breaks']}/{x['n']}",pct(x['broken_rate'])] for x in r['stages_inclusive']])
text+="\n\nIncluding timeout points gives 39.1% after a first break and 36.7% after a second. These do not replace the original pooled 39.6% after-any-break result: the new stage-specific denominators differ. Injury-free and pre-final-minute stage tables, team-stage choices, every exact substitution count, workload-stage tables, and role proxies are in descriptive_results.json. Excluding in-point timeouts may select on events after the lineup decision; neither cohort is a causal comparison.\n"
text+="\n## Next research steps\n\n"+"\n".join(f"{i+1}. {s}" for i,s in enumerate(next_steps))
text+="\n\n## Sources and reproducibility\n\n"+"\n".join(f"- {a}: {b}" for a,b in sources)+"\n\nThe independent check reconciled all 4,994 known stages to both original goal streams, 1,470 available post-break lineup comparisons to raw line markers, 4,524 previous-point throw counts, and all 5,059 timeout masks. Thirteen focused tests passed. Film, weather and historical-season validation remain pending.\n"
(HERE/"descriptive_findings.md").write_text(text)

parser=argparse.ArgumentParser();parser.add_argument("--docx",type=Path);args=parser.parse_args()
if args.docx:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    doc=Document();section=doc.sections[0]
    section.top_margin=section.bottom_margin=Inches(.65)
    section.left_margin=section.right_margin=Inches(.75)
    section.page_width=Inches(8.5);section.page_height=Inches(11)
    for name in ["Normal","Title","Subtitle","Heading 1","Heading 2","List Bullet","List Number"]:
        s=doc.styles[name];s.font.name="Arial";s.font.color.rgb=RGBColor.from_string("182C4D")
        s.paragraph_format.space_after=Pt(6);s.paragraph_format.widow_control=True
    doc.styles["Normal"].font.size=Pt(10.5);doc.styles["Normal"].paragraph_format.line_spacing=1.04
    doc.styles["Title"].font.size=Pt(23);doc.styles["Title"].font.bold=True
    doc.styles["Heading 1"].font.size=Pt(15);doc.styles["Heading 1"].paragraph_format.space_before=Pt(8)
    doc.styles["Heading 2"].font.size=Pt(12)
    doc.core_properties.title="UFA Break Runs: Coaching Decisions After a Break"
    doc.core_properties.author="Teddy Taussig";doc.core_properties.last_modified_by=""
    def para(t,style=None):return doc.add_paragraph(t,style)
    def table(headers,data,widths=None,size=9.5):
        t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
        widths=widths or [7/len(headers)]*len(headers)
        for col,w in zip(t.columns,widths):col.width=Inches(w)
        for i,row in enumerate([headers]+data):
            cells=t.rows[0].cells if i==0 else t.add_row().cells
            trpr=cells[0]._tc.getparent().get_or_add_trPr();trpr.append(OxmlElement("w:cantSplit"))
            if i==0:trpr.append(OxmlElement("w:tblHeader"))
            for j,(cell,value,w) in enumerate(zip(cells,row,widths)):
                cell.width=Inches(w);p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(5);p.paragraph_format.space_before=Pt(4)
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.RIGHT
                run=p.add_run(str(value));run.font.size=Pt(size);run.bold=i==0
                if i==0:
                    sh=OxmlElement("w:shd");sh.set(qn("w:fill"),"EAF1FA");cell._tc.get_or_add_tcPr().append(sh)
        doc.add_paragraph().paragraph_format.space_after=Pt(0)
    para("UFA Break Runs", "Title");para("Coaching decisions after a break", "Subtitle");para("December 7, 2026")
    para(intro);para(scope)
    para("How often does the next break happen?","Heading 1")
    table(["Transition","Breaks / chances","Rate","95% interval"],stages,[1.2,1.8,1.2,2.8])
    para(stage_interpretation);para(eligibility)
    doc.add_page_break()
    para("Who plays the next point?","Heading 1")
    table(["Prior breaks","Players changed","Times observed","Percentage of lineup choices","Broken again"],subrows,[.8,1.1,1.2,1.7,2.2],9.3)
    para(line_note)
    para("Heavier workload goes with more changes","Heading 1")
    table(["Previous-point throws","Known lineups","Mean players changed"],workrows,[2.4,1.8,2.8])
    para(work_note);para(duration_note)
    para("The clear descriptive difference","Heading 2")
    para("All seven changed in 43.3% of known first-break decisions, versus 57.2% after a second break. The same seven returned in 9.8% versus 0.8%. These patterns motivate separate stages; they do not tell us that a particular policy caused a better outcome.")
    doc.add_page_break()
    para("What this changes about the study","Heading 1")
    para(role_note)
    for s in next_steps:para(s,"List Number")
    para("Evidence and interpretation","Heading 2")
    para("The next step is a review of these descriptions, followed by comparisons of similar situations. The current evidence does not establish a wind effect, an optimal substitution or psychological momentum. The 2026 pilot has already been explored, so later confirmation needs genuinely unexamined data.")
    para("Sources","Heading 2")
    for a,b in sources:
        p=para(f"{a}: {b}")
        for run in p.runs:run.font.size=Pt(8)
    doc.add_page_break()
    para("Team patterns in the 2026 pilot","Heading 1")
    para(team_note)
    table(["Team","Ordinary broken rate","Usable next-point comparisons","Same seven","Change seven"],teamrows,[1.9,1.55,1.6,.9,1.05],8.7)
    para(team_example)
    para("Teams appearing at longer run stages already have higher ordinary broken rates on average. Team and opponent strength therefore belong in the later comparison. Across the 22 teams, the correlation between ordinary broken rate and keeping all seven is weakly positive (Pearson r = 0.18); this team-level association does not support a recommendation.")
    p=para("Reproducible results and definitions: research/break_runs/descriptive_results.json and descriptive_protocol.json. Raw-record verification and 13 focused tests passed; film, weather and historical-season validation remain pending.")
    for run in p.runs:run.font.size=Pt(8.5)
    args.docx.parent.mkdir(parents=True,exist_ok=True);doc.save(args.docx)
    print(args.docx)
print(HERE/"descriptive_findings.md")
