"""Render the reviewed follow-up findings to Markdown and Word.

Run figures with the research environment, then author DOCX with bundled Python:
  .venv/bin/python research/break_runs/write_followup.py --figures
  <bundled-python> research/break_runs/write_followup.py
"""
from pathlib import Path
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
import json

HERE=Path(__file__).resolve().parent
FIG=HERE/'artifacts/followup_figures'
J=json.loads((HERE/'followup_results.json').read_text())

REPORT_BLUE = '36546B'
TABLE_ROW_TINT = 'F2F5F8'

WIND_HEADING = 'Does wind help explain repeat breaks?'
WIND = json.loads((HERE / 'wind/repeat_break_results.json').read_text())
CALM, STRONG = (WIND['rates'][condition] for condition in ('calm', 'strong'))
WIND_EFFECT = WIND['adjusted_strong_minus_calm']
WIND_SUMMARY = (
    f'Across {WIND["matched_outdoor"]} outdoor games covering all {WIND["franchises"]} teams, defenses broke again on '
    f'{STRONG["rate"]:.1%} of chances in strong wind along the field ({STRONG["second_breaks"]}/{STRONG["chances"]}) '
    f'and {CALM["rate"]:.1%} in calm weather ({CALM["second_breaks"]}/{CALM["chances"]:,}). '
    f'After accounting for teams, venue and game situation, the difference was inconclusive '
    f'({WIND_EFFECT["risk_difference_pp"]:+.1f} percentage points, p = {WIND_EFFECT["p_value"]:.2f}). '
    'We still need each team’s attacking end to identify upwind breaks.'
)
WIND_TEAM_HEADING = 'Wind and second breaks by team'
WIND_TEAM_INTRO = (
    'Home and away counts show outdoor games with wind estimates out of all audited games. '
    'Home wind is the median speed along the field at the scheduled start. '
    'The last two columns count second breaks scored out of chances, home and away combined.'
)
WIND_TEAM_NOTE = (
    'Calm means total wind under 5 mph. Strong means at least 10 mph along the field. '
    'A dash means the team had no eligible chances. Runs end at a recorded timeout. '
    f'Of {WIND["audited_games"]} audited games, {WIND["rates"]["indoor"]["games"]} were confirmed indoors '
    f'and {WIND["rates"]["unknown"]["games"]} still lack a wind classification.'
)


def wind_team_table():
    headers = ['Team', 'Home games\nmatched', 'Away games\nmatched', 'Home wind\n(mph)', 'Calm\nbreaks/chances', 'Strong wind\nbreaks/chances']
    rows = []
    with (HERE / 'wind/team_wind_summary.csv').open(newline='') as handle:
        for team in csv.DictReader(handle):
            counts = [f'{team[f"Outdoor {side} games with wind"]}/{team[f"Audited {side} games"]}' for side in ('home', 'away')]
            median = team['Median home wind along field (mph)']
            median = str(Decimal(median).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)) if median else '—'
            chances = []
            for group in ('Calm', 'Strong lengthwise'):
                n = int(team[f'{group} chances'])
                chances.append(f'{team[f"{group} second breaks"]}/{n}' if n else '—')
            rows.append([team['Team'], *counts, median, *chances])
    return headers, rows


def pct(x):return f'{100*x:.1f}%'
def pval(x):return '<0.0001' if x<.0001 else f'{x:.4f}' if x<.001 else f'{x:.3f}'
def interval(x):return f'{x[0]:+.1f} to {x[1]:+.1f}'


def year_figure(path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    settings = {'font.family': 'Georgia', 'font.size': 9, 'axes.axisbelow': True,
                'axes.edgecolor': 'white', 'text.color': '#' + REPORT_BLUE}
    with plt.rc_context(settings):
        fig, axes = plt.subplots(2, 2, figsize=(6.90, 2.80), sharey=True)
        fig.subplots_adjust(left=.063, right=.984, bottom=.09, top=.915, wspace=.17, hspace=.74)
        for stage, (ax, title) in enumerate(zip(axes.flat, ('First break', 'Second break', 'Third break', 'Fourth break'))):
            rows = [r for r in J['year_comparison']['rates'] if r['prior_breaks'] == stage]
            years = [r['season'] for r in rows]
            rates = [100 * r['rate'] for r in rows]
            low = [rate - 100 * r['ci95'][0] for rate, r in zip(rates, rows)]
            high = [100 * r['ci95'][1] - rate for rate, r in zip(rates, rows)]
            ax.errorbar(years, rates, yerr=[low, high], fmt='o-', color='#416781',
                        linewidth=1.3, markersize=4, markerfacecolor='white', markeredgewidth=1,
                        ecolor='#5D788C', elinewidth=.9, capsize=2.5)
            ax.set_title(title, loc='left', fontweight='bold', fontsize=10.5, pad=5,
                         color='#' + REPORT_BLUE)
            ax.set_xlim(min(years) - .27, max(years) + .27)
            ax.set_xticks(years)
            ax.set_ylim(0, 75)
            ax.set_yticks([0, 25, 50, 75], labels=['0%', '25%', '50%', '75%'])
            ax.grid(axis='y', color='#D7E0E6', linewidth=.5)
            ax.tick_params(axis='both', length=0, pad=3, labelsize=8.5, colors='#455561')
            for spine in ax.spines.values():
                spine.set_visible(False)
        fig.savefig(path, dpi=300, facecolor='white')
        plt.close(fig)


def figures():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    import numpy as np
    FIG.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'Arial','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.spines.left':False,
                         'axes.spines.bottom':False,'axes.axisbelow':True})
    navy='#224D6B'; teal='#277E80'
    rates=J['stage_2026']['linked']['rates']
    y=np.array([r['rate']*100 for r in rates]);cis=np.array([r['ci95'] for r in rates])*100
    fig,ax=plt.subplots(figsize=(6.8,2.65),layout='constrained')
    ax.errorbar(range(4),y,yerr=[y-cis[:,0],cis[:,1]-y],fmt='o',color=navy,
                capsize=5,markersize=8,linewidth=2)
    ax.set(xticks=range(4),xticklabels=['First break\n0 to 1','Second break\n1 to 2','Third break\n2 to 3','Fourth break\n3 to 4'],
           ylim=(0,75),xlim=(-.4,3.4),ylabel='Break rate')
    ax.yaxis.set_major_formatter(PercentFormatter());ax.grid(axis='y',color='#DEE3E7')
    for i,r in enumerate(rates):ax.text(i,cis[i,1]+3,f"{pct(r['rate'])}\n{r['successes']}/{r['n']}",ha='center',fontsize=10)
    fig.savefig(FIG/'stage_rates.png',dpi=220);plt.close(fig)
    year_figure(FIG / 'year_rates.png')
    fig,ax=plt.subplots(figsize=(6.8,2.2),layout='constrained')
    z=J['models']['all_seasons']['coefficients']
    for i,r in enumerate(z):
        x=r['risk_difference_pp'];lo,hi=r['ci95_pp']
        ax.errorbar(x,2-i,xerr=[[x-lo],[hi-x]],fmt='o',color=teal,capsize=4,markersize=7,linewidth=2)
        ax.text(5.2,2-i,f'{x:+.1f} pp',va='center',fontsize=10)
    ax.axvline(0,color='#8A9198',linestyle='--',linewidth=1)
    ax.set(yticks=[2,1,0],yticklabels=['1-3 changed','4-6 changed','All 7 changed'],
           xlim=(-15,8),ylim=(-.6,2.6),xlabel='Adjusted difference in hold probability versus no changes (percentage points)')
    ax.grid(axis='x',color='#DEE3E7')
    fig.savefig(FIG/'outcome_associations.png',dpi=220);plt.close(fig)


def blocks():
    b=[]
    def p(t):b.append(('p',t))
    def h(t):b.append(('h',t))
    def table(headers,rows,widths=None):b.append(('table',headers,rows,widths))
    def image(name,caption):b.append(('image',name,caption))
    def page():b.append(('page',))
    b.append(('title','UFA Break Runs and Substitution Decisions'))
    p('Teddy Taussig | Research follow-up | December 7, 2026')
    h('Executive Summary')
    p('The 250-to-252 discrepancy comes from the timeout filter changing which points qualify at each stage. The original rows are separate samples. A new linked cohort follows the same eligible runs forward and gives 237 second breaks in 643 chances, followed by 200 chances for a third break. [1]')
    p('Across the audited 2021-2026 data, there is evidence that substitution choices and next-point outcomes are related. Replacing all seven players is associated with a 7.5 percentage-point lower hold probability than making no changes after adjustment (95% interval -12.4 to -2.7; adjusted p = 0.007). Coach selection, wind and player quality still prevent a causal recommendation. [1]')
    p('For 2026, only the increase from the first-break rate to the second-break rate is significant after multiple-testing correction. The one clear adjacent-year change is the first-break rate rising from 21.5% in 2022 to 26.3% in 2023. Heavier points are associated with more substitutions. Returning original players is common, but its adjusted outcome advantage remains uncertain. [1]')
    h('Why 250 became 252')
    table(['Reconciliation of the original 2026 rows','Points'],[
        ['Second breaks counted in the earlier row','250'],
        ['Lose the next comparison because of a timeout','-23'],
        ['Lose an adjacent scored comparison at a boundary or gap','-18'],
        ['Enter after an older timeout falls outside the two-point filter','+43'],
        ['Eligible chances in the next row','252']], [5.9,1.0])
    p('The arithmetic is 250 - 41 + 43 = 252. All 43 additions have a timeout on the first broken point, followed by two points without a recorded timeout. Their second break was excluded, but the next opportunity passed the rolling filter. This makes the earlier display misleading if read as a funnel. [1]')
    p('A break is a goal by the team that started the point on defense. A hold is a goal by the team that received the pull. Each chance below is one observed scored point, with an identifiable position in a run.')

    page();h('Only the first increase is clear in 2026')
    p('The linked sample starts with eligible first-break opportunities and keeps later points only when their preceding break is also eligible in that same run. A timeout or missing comparison ends follow-up for that run. Quarter starts and holds reset the run. [1]')
    image('stage_rates.png','2026 linked cohort, 127 audited games. Labels show breaks/chances. Bars are pointwise 95% whole-game bootstrap intervals. Source [1].')
    table(['Stage','Breaks / chances','Break rate','95% interval'],[
        [f'{r["prior_breaks"]} to {r["prior_breaks"]+1}',f'{r["successes"]} / {r["n"]}',pct(r['rate']),f"{pct(r['ci95'][0])} to {pct(r['ci95'][1])}"] for r in J['stage_2026']['linked']['rates']], [1.1,1.7,1.4,2.7])
    table(['Compared with preceding stage','Change in rate','Adjusted p','Significant'],[
        [f'{r["higher_stage"]} to {r["higher_stage"]+1} versus {r["reference_stage"]} to {r["reference_stage"]+1}',f'{r["difference_pp"]:+.1f} pp',pval(r['p_holm']),'Yes' if r['significant_05_holm'] else 'No'] for r in J['stage_2026']['linked']['adjacent_contrasts']], [3.2,1.2,1.3,1.2])
    p('The second-break rate is 9.9 percentage points higher than the first-break rate (95% difference interval +5.7 to +14.5). The later increases are imprecise; the fourth-break rate has only 65 chances. All three tests account for related points within a game and use Holm correction. A nonsignificant result does not establish equal rates.')
    p('Keeping the original rolling filter gives 36.9%, 36.9% and 40.4% for the second, third and fourth breaks; it reaches the same significance conclusion. Including timeout-affected points also reaches that conclusion. The fourth-break estimate changes with eligibility, so its exact size is sensitive to the filter.')
    p('These are comparisons of observed run stages. They do not isolate momentum. A Miller-Sanjurjo-adjusted momentum analysis, with direction and lineup effects addressed, remains a separate step.')
    page();h('The clearest year change is from 2022 to 2023')
    p('Using the same linked rules each year, the first-break rate rose by 4.8 percentage points from 2022 to 2023 (95% interval +2.7 to +7.0; Holm-adjusted p = 0.00026). No other adjacent-year comparison survives correction across all 20 tests. [1]')
    image('year_rates.png','Audited regular-season games, linked cohort. All panels share the same percentage scale. Bars show pointwise 95% intervals. Source [1].')
    yr=J['year_comparison']['rates']
    table(['Year','First break','Second break','Third break','Fourth break'],[
        [str(y)]+[f"{pct(r['rate'])}\n{r['successes']}/{r['n']}" for k in range(4) for r in yr if r['season']==y and r['prior_breaks']==k]
        for y in range(2021,2027)], [.65,1.56,1.56,1.56,1.57])
    p('Each cell gives the rate and breaks/chances. An overall six-year test also detects variation in the first-break rate (adjusted p < 0.0001) and second-break rate (p = 0.003). This does not imply that a particular adjacent pair differs at the second stage.')
    p('Restricting both opponents to 17 team IDs present every year keeps the 2022-to-2023 first-break change significant (+5.4 points; adjusted p = 0.021). The overall second-break year effect disappears in that sensitivity (p = 1.000). Team composition and reduced sample size both affect that comparison.')
    p('These estimates describe the audited sample, with exclusions listed in Coverage and methods. Schedule, roster, venue and rule differences have not been identified as causes of the year change.')

    page();h('A full change can bring the original line back')
    p('For the receiving team in 2026, the requested groups are 0, 1-3, 4-6 and 7 players changed. The following table preserves the original rolling timeout filter and compares the previous closing seven with the next starting seven. [1]')
    a=[r for r in J['regrouped_lineups'] if r['season']==2026]
    table(['Players changed','After one break\npoints (% of 674)','After two breaks\npoints (% of 250)'],[
        [g]+[f"{r['n']} ({pct(r['n']/den)})" for k,den in [(1,674),(2,250)] for r in a if r['prior_breaks']==k and r['sub_group_requested']==g]
        for g in ['0','1-3','4-6','7']], [2.15,2.37,2.38])
    p('The 674 and 250 denominators are observed next points with known lineups. Four of 678 chances after one break and two of 252 after two breaks have unknown lineups. A 1-3-player change may include defensive crossovers; the count alone does not establish player roles. A 4-6-player change likewise does not identify who the key players are.')
    h('Compare the next seven with both earlier lineups')
    p('A = starters on the first broken point; B = starters on the second broken point; C = starters on the next point. The two columns below compare C with A and C with B. Both use opening lineups and the same 250 known cases. [1]')
    orig=[r for r in J['after_two_vs_original'] if r['season']==2026]
    prev=[r for r in J['after_two_vs_previous'] if r['season']==2026]
    table(['Players different','From original seven A','From previous seven B'],[
        [g]+[f"{r['n']} ({pct(r['n']/250)})" for source,key in [(orig,'original_change_group'),(prev,'previous_opening_change_group')] for r in source if r[key]==g]
        for g in ['0','1-3','4-6','7']], [1.6,2.65,2.65])
    p('In 74/250 cases (29.6%), the next point starts with exactly the original seven. In 142/250 (56.8%), all seven differ from the previous starters. These statements can both be true: A plays, B replaces A, then A returns.')
    p('The 142 differs from the 143 in the first table because the first table uses the previous closing lineup, while this comparison uses its starting lineup. Recorded within-point substitutions can change those identities.')
    p('For the stricter check that original players actually sat the intervening point, exclude timeouts and injury markers on the first two points. Among 184 eligible cases, at least one original player returned after sitting in 149 (81.0%). All seven original players sat and returned in 44 (23.9%). These are counts of points, not counts of individual players. Raw lineup records have not been checked against video.')

    page();h('Possessions add useful workload information')
    p('Workload includes throws and possessions by both teams during the preceding point. On a broken point, resolved possession totals are even: 2 means one possession for each team; 4 means two each; 6 or more means at least three each. These are exposure proxies, not direct measurements of fatigue. [1]')
    z=[r for r in J['workload_tables']['prior_possessions_band'] if r['season']==2026]
    table(['Previous-point possessions','Known lineups','Average players changed','All seven changed'],[
        [label,str(r['known_lineups']),f"{r['mean_players_changed']:.2f}",f"{r['full_change_n']}/{r['known_lineups']} ({pct(r['full_change_n']/r['known_lineups'])})"]
        for band,label in [('1-2','2'),('3-4','4'),('5+','6 or more')] for r in z if r['prior_possessions_band']==band], [2.0,1.3,1.7,1.9])
    p('Across 1,068 known-lineup points after at least one break in 2026, more possessions are associated with more changes (rank correlation 0.136; 95% interval 0.077 to 0.188). The corresponding association is stronger for throws (0.301; interval 0.235 to 0.367). Both adjusted p-values are 0.0015 in the exploratory whole-game bootstrap tests.')
    h('Throws and possessions describe different demands')
    j=[r for r in J['workload_tables']['joint_workload'] if r['season']==2026]
    table(['Previous-point workload','Known lineups','Average changed','All seven changed'],[
        [r['joint_workload'].replace('1-2 possessions','2 possessions'),str(r['known_lineups']),f"{r['mean_players_changed']:.2f}",pct(r['full_change_n']/r['known_lineups'])] for r in j], [2.55,1.25,1.3,1.8])
    p('Teams changed about 4.91 players after points with at most 20 throws and two possessions, versus 6.06 after points with over 20 throws and at least four possessions. The four-cell comparison keeps the two workload measures visible instead of choosing an unsupported numerical weight for each.')
    p('Clock duration also correlates with substitutions (0.279; interval 0.206 to 0.355; adjusted p = 0.0015), but only 659 known-lineup cases have a consistent duration in both event streams. Missing duration limits that comparison.')
    p('The cutoff of 20 throws and the possession bands organize the descriptive analysis; they are not validated fatigue thresholds. These workload summaries include all observed run lengths, whereas the significance tests for extending a run stop at the fourth break.')

    page();h('Full line changes are associated with fewer next point holds')
    p('The outcome comparison includes 5,871 scored next points after one or two breaks across 819 games in 2021-2026. Prior break history must be free of recorded timeouts and the relevant lineups must be known. Current-point timeouts remain included because they occur after the starting-line decision. A hold means the receiving team scores and stops the break run. [1]')
    # Pool numerators and denominators across seasons and stages.
    raw=[]
    for g in ['0','1-3','4-6','7']:
        rr=[r for r in J['outcome_rates'] if r['sub_group_requested']==g]
        n=sum(r['n'] for r in rr);holds=sum(r['holds'] for r in rr)
        raw.append([g,f'{holds}/{n}',pct(holds/n)])
    table(['Players changed','Next points held / observed','Unadjusted hold rate'],raw,[1.6,2.65,2.65])
    image('outcome_associations.png','Adjusted associations, 2021-2026. Bars are pointwise 95% game-clustered intervals. Reference is 0 changes. Source [1].')
    table(['Change group versus 0','Adjusted difference','Adjusted p'],[
        [r['term'].replace('changes_',''),f"{r['risk_difference_pp']:+.1f} pp",pval(r['p_holm'])] for r in J['models']['all_seasons']['coefficients']], [2.7,2.5,1.7])
    p('Adjustment includes the receiving team, opponent, season, quarter, score margin, game clock, prior run stage, throws and possessions. Full changes remain associated with a lower hold probability when injury-affected pairs are excluded (-8.8 points; adjusted p = 0.002) and with the rolling timeout filter (-7.0; p = 0.021). In 2026 alone, that estimate is less precise and not significant (-11.4; p = 0.315).')
    p('There is no clear evidence that the substitution association differs after the combined high-workload condition (joint interaction p = 0.956). That test has wide uncertainty, particularly for keeping all seven after heavy points.')
    p('For 1,045 eligible points after two breaks, returning at least one original player is associated with +9.9 points in hold probability (95% interval +1.7 to +18.0). Its p-value rises from 0.018 to 0.072 after correcting four comparisons, so this is a suggestive result to investigate. Coaches may choose changes because of fatigue, matchup or weak play; these associations do not establish which choice would improve the same situation.')

    page();h(WIND_HEADING)
    p(WIND_SUMMARY)
    b.append(('link', 'Weather data and field orientations', 'wind/README.md'))
    b.append(('link', 'Wind and second breaks for all teams', 'wind/team_wind_summary.csv'))

    page();h('Coverage and methods')
    p('The source audit retained 821 regular-season games and 32,392 scored points. Event streams must agree with the recorded final score and with each other on the point context. Unknown run histories stay unknown after a gap until a hold resets the sequence. End-of-period possessions without a goal are censored. [2, 3]')
    table(['Season','Scheduled final games','Missing logs','Score mismatches','Audited games'],[
        [str(r['season']),str(r['scheduled_final_regular_games']),str(r['missing_logs']),str(r['score_mismatch_games']),str(r['audited_games'])] for r in J['scope']], [.75,1.65,1.35,1.7,1.45])
    p('The historical export contains 759 games, including games outside the regular-season target. All exported game and event totals reconcile to the database inventory and there are no duplicate event positions. The analysis then applies the regular-season and score checks above. Historical sources are live database exports; 2026 uses the larger preserved raw-event collection. [2, 3]')
    h('Three samples answer different questions')
    p('Original rolling sample: a point qualifies when neither it nor its immediate predecessor has a recorded timeout. Run stage is assigned before filtering. This preserves the earlier descriptive lineup comparison and allows later stages to re-enter after a timeout.')
    p('Linked sample: a later stage also requires its immediately preceding break to belong to the linked cohort. It prevents re-entry within a run and supports a nested display. Eligibility still depends on recorded timeouts, so this is a selected sample of opportunities.')
    p('Outcome sample: after one or two breaks, require known lineups and timeout-free prior break history. Include current-point timeouts to avoid excluding a consequence of the decision or next-point play. There are 670 such current-timeout points among the 5,871 outcomes. The outcome and linked tables therefore have different denominators by design.')
    h('How significance was assessed')
    p('Stage tests use game-clustered ratio covariance and two-sided t tests, with 10,000 whole-game bootstrap draws for confidence intervals. All three adjacent-stage comparisons form one Holm family. Year tests use independent annual game clusters and Welch-Satterthwaite degrees of freedom; all 20 adjacent-year contrasts form one family. Four omnibus year tests form another.')
    p('Workload tests recompute Spearman correlations in 2,000 whole-game resamples and use centered, two-sided approximate bootstrap tests; the three workload comparisons receive Holm correction. The reported p = 0.0015 is the adjusted simulation-resolution floor, not a more precisely estimated tail probability.')
    p('Outcome models are linear probability regressions with game-clustered CR1 covariance and t intervals. Three substitution contrasts are corrected together; the return model corrects four coefficients together. Three workload interaction contrasts form their own family. All confidence intervals shown are pointwise, not multiplicity-adjusted. The analyses and sensitivity models are exploratory.')

    page();h('Interpretation and reproducibility')
    p('Game clustering handles related points within a game. It does not additionally model dependence between games played by the same franchise or across seasons. The stable-team check uses recorded team IDs; it does not prove constant rosters, venues or franchise identity.')
    p('The main outcome model has full column rank. Six of its 5,871 fitted probabilities exceed 1, a known limitation of linear probability models. They were not clipped or used as individual forecasts. The 2026-only model has 14 such predictions among 1,001 points. A logistic model is a useful follow-up for model-form sensitivity before using individual predictions.')
    p('The strict returning-player comparison has only 26 no-change cases across all seasons. Its interval and corrected p-value should guide interpretation. Counts of replacements do not prove O-line or D-line roles, and opening-line records alone cannot establish that someone sat a whole point when substitution markers intervene.')
    p('The next comparison asks whether substitution choices still predict holds among teams facing similar opponents, workloads and wind conditions. The current outcome model excludes wind, attacking direction, individual player ability and cumulative minutes. Coaches selected the lineups. A momentum claim also requires an appropriate streak-bias correction and null model.')
    h('Sources and saved calculations')
    p('[1] Derived results: followup_results.json; definitions: followup_protocol.json; point construction: followup_data.py; inference: followup_stats.py. All are in research/break_runs. The initial protocol preceded the new inference; precise implementation details are also recorded with the results.')
    p('[2] Historical source: prod.game_events_raw, read-only export on December 7, 2026. The saved query is historical_export.sql. historical_source_receipt.json records counts and SHA-256 hashes. Normalized per-game JSON and the compressed export are preserved in artifacts/historical_raw.')
    p('[3] Schedule and team records: data/database-exports/2026-10-12/games.csv and teams.csv. Preserved 2026 event logs: research/dead_disc_study/raw_events. Score and point exclusions are listed in followup_audit.json. The original pilot and earlier descriptive result files remain available separately.')
    p('[4] Verification: check_followup.py independently reconstructs run stages from both raw event streams, checks source lineup identities, throw counts and possession identities, and compares unchanged 2026 fields with the earlier extract. followup_verification.json records the results and hashes. All 20 parser, cohort and inference regression tests passed.')
    p('[5] Method references: Statsmodels documentation for cov_cluster and multipletests, and SciPy documentation for spearmanr. The calculations use NumPy and SciPy implementations in the saved script; Statsmodels was consulted as a reference, not used as the installed analysis package.')
    b.append(('link','Game-cluster covariance reference','https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_cluster.html'))
    b.append(('link','Holm multiple-testing reference','https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html'))
    b.append(('link','Spearman correlation reference','https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html'))
    p('Reproduce from the repository root with the existing research environment: run followup_data.py, then followup_stats.py, then check_followup.py. Each script lives under research/break_runs. The saved raw source files are required. Generate the figures with write_followup.py --figures, then generate the document with the bundled document Python runtime.')
    return b


def significance(p):
    return 'Significant' if p < 0.05 else 'Not significant'


def adjusted_p(p):
    if p < 0.001:
        return '< 0.001'
    if p < 0.01:
        return f'{p:.4f}'.rstrip('0')
    return f'{p:.3f}'


def brief_blocks():
    """The coaching handout uses the same saved estimates as the full Markdown report."""
    groups = ['0', '1-3', '4-6', '7']
    model = J['models']['all_seasons']
    effects = {row['term']: row for row in model['coefficients']}
    full_change = effects['changes_7']
    lo, hi = full_change['ci95_pp']
    scope = model['diagnostics']
    yield 'title', 'UFA Break Runs and Substitution Decisions'
    yield 'h', 'Which lineups stopped the break run?'
    yield 'lead', (
        f'Keeping the same seven was associated with a {abs(full_change["risk_difference_pp"]):.1f} '
        f'percentage-point higher chance of holding than replacing all seven '
        f'(95% confidence interval {abs(hi):.1f} to {abs(lo):.1f} points).'
    )
    yield 'p', (
        f'We compared {scope["n"]:,} next points after one or two breaks in {scope["games"]:,} games '
        'from 2021 to 2026. Each adjusted difference is relative to keeping the same seven.'
    )
    rows = []
    for group in groups:
        samples = [r for r in J['outcome_rates'] if r['sub_group_requested'] == group]
        n = sum(r['n'] for r in samples)
        holds = sum(r['holds'] for r in samples)
        label = {'0': '0 (same seven)', '7': '7 (all seven)'}.get(group, group.replace('-', '–'))
        row = [label, f'{holds:,} / {n:,}', pct(holds / n)]
        if group == '0':
            row.extend(['—', '—', 'Reference'])
        else:
            effect = effects['changes_' + group]
            delta = f'{effect["risk_difference_pp"]:.1f}'.replace('-', '−')
            row.extend([delta, adjusted_p(effect['p_holm']), significance(effect['p_holm'])])
        rows.append(row)
    yield ('table', ['Players replaced', 'Holds / next points', 'Hold rate',
                     'Adjusted gap\n(pct. points)', 'Adjusted p', 'Finding'],
           rows, [1.29, 1.34, .84, 1.24, .96, 1.23], {0, 5})
    yield 'note', (
        'Changing 1–3 players had the highest observed hold rate and nearly the same adjusted rate as keeping '
        'all seven. The model accounts for both teams, season, score, time, prior breaks and workload. '
        'Coaches chose the lineups. The model excludes wind and individual player ability.'
    )
    yield 'h', 'Which lineup findings were inconclusive?'
    returned_model = J['models']['original_player_returned']
    returned = next(r for r in returned_model['coefficients'] if r['term'] == 'original_player_returned')
    yield 'finding', significance(returned['p_holm']), (
        'After two breaks, bringing back at least one original player who sat the second point was '
        f'associated with a {returned["risk_difference_pp"]:.1f} percentage-point higher chance of holding '
        f'than bringing nobody back ({returned_model["diagnostics"]["n"]:,} points, adjusted p = '
        f'{adjusted_p(returned["p_holm"])}).'
    )
    one_season = next(r for r in J['models']['2026']['coefficients'] if r['term'] == 'changes_7')
    yield 'finding', significance(one_season['p_holm']), (
        'In 2026 alone, the estimated hold rate was '
        f'{abs(one_season["risk_difference_pp"]):.1f} percentage points lower for a full change than for '
        f'keeping all seven (adjusted p = {adjusted_p(one_season["p_holm"])}).'
    )
    yield 'note', (
        'Throughout, significance means p < 0.05. Related comparisons use the Holm correction. '
        'The outcome analysis excludes recorded timeouts during the preceding breaks and includes '
        'timeouts during the next point, after the starters were chosen.'
    )

    yield ('page',)
    yield 'h', 'When did the defense break again?'
    linked = J['stage_2026']['linked']
    rates = {r['prior_breaks']: r for r in linked['rates']}
    tests = {r['higher_stage']: r for r in linked['adjacent_contrasts']}
    yield 'lead', (
        f'In {rates[0]["games"]} games in 2026, the defense scored on {pct(rates[1]["rate"])} of '
        f'points after one break, compared with {pct(rates[0]["rate"])} with no break in progress. '
        'This was the only significant increase from one stage to the next.'
    )
    labels = ['None yet', '1 break', '2 breaks', '3 breaks']
    rows = []
    for k, label in enumerate(labels):
        r = rates[k]
        row = [label, f'{r["successes"]:,} / {r["n"]:,}', pct(r['rate'])]
        row.extend([adjusted_p(tests[k]['p_holm']), significance(tests[k]['p_holm'])]
                   if k else ['—', 'Reference'])
        rows.append(row)
    yield ('table', ['Breaks already in a row', 'Breaks / chances', 'Break rate',
                     'Adjusted p vs.\nprevious row', 'Finding'],
           rows, [1.65, 1.47, .92, 1.45, 1.41], {0, 4})
    yield 'note', (
        'The earlier count went from 250 second breaks to 252 chances for a third because runs '
        'could re-enter once an earlier timeout fell outside the two-point check. Here each run ends '
        'at a recorded timeout, a gap or the quarter break. Of the 237 second breaks, 200 had an eligible next point.'
    )
    yield 'h', 'What changed from year to year?'
    annual = J['year_comparison']
    year_test = next(r for r in annual['adjacent_year_contrasts'] if r['significant_05_holm'])
    from_year, to_year = year_test['from_year'], year_test['to_year']
    first = {r['season']: r for r in annual['rates'] if r['prior_breaks'] == 0}
    yield 'finding', significance(year_test['p_holm']), (
        f'The first-break rate rose from {pct(first[from_year]["rate"])} in {from_year} to '
        f'{pct(first[to_year]["rate"])} in {to_year} (adjusted p < 0.001). This was the only significant '
        f'change in {len(annual["adjacent_year_contrasts"])} comparisons between consecutive seasons.'
    )
    yield 'image', 'year_rates.png', (
        'Break rates in each season. The bars show 95% confidence intervals.'
    )
    yield 'note', (
        'Across all six seasons, first- and second-break rates varied significantly (adjusted p < 0.001 '
        'and p = 0.003). Among the 17 teams present every season, only the first-break result remained significant.'
    )

    yield ('page',)
    yield 'h', 'Who played the next point in 2026?'
    rolling = [r for r in J['regrouped_lineups'] if r['season'] == 2026]
    cases = [
        ('1 break', 'Finished the first break', [r for r in rolling if r['prior_breaks'] == 1], 'sub_group_requested'),
        ('2 breaks', 'Finished the second break', [r for r in rolling if r['prior_breaks'] == 2], 'sub_group_requested'),
        ('2 breaks', 'Started the second break', J['after_two_vs_previous'], 'previous_opening_change_group'),
        ('2 breaks', 'Started the first break', J['after_two_vs_original'], 'original_change_group'),
    ]
    rows = []
    for stage, comparison, records, key in cases:
        counts = {r[key]: r['n'] for r in records if r['season'] == 2026 and r[key] in groups}
        rows.append([stage, comparison, sum(counts.values())] + [counts[g] for g in groups])
    one, two = rows[:2]
    yield 'p', (
        f'The receiving team replaced all seven on {one[-1]} of {one[2]} next points after one break '
        f'({pct(one[-1] / one[2])}) and {two[-1]} of {two[2]} after two breaks '
        f'({pct(two[-1] / two[2])}). These are observed lineup choices.'
    )
    yield ('table', ['After', 'Compared with the seven who…', 'Next points', '0 new', '1–3 new', '4–6 new', '7 new'],
           rows, [.83, 2.00, .91, .72, .80, .80, .84], {0, 1})
    yield 'note', (
        '“New” means different from the lineup named in that row. The last three rows use the same 250 '
        'points. Players can change during a point. Each counted point and the point immediately before '
        'it had no recorded timeout.'
    )
    yield 'h', 'Returning after sitting a point'
    strict = [r for r in J['returning_strict'] if r['season'] == 2026]
    total = sum(r['n'] for r in strict)
    any_back = sum(r['n'] for r in strict if r['original_returning_count'] > 0)
    all_back = next(r['n'] for r in strict if r['original_returning_count'] == 7)
    yield 'p', (
        f'In {any_back} of {total} points where the game log identified who sat the second break '
        f'({pct(any_back / total)}), at least one player from the first break returned. '
        f'All seven sat and returned in {all_back} of {total} ({pct(all_back / total)}).'
    )
    yield 'h', 'How did workload relate to substitutions and scoring?'
    correlations = J['workload_associations_2026']
    workload_p = correlations[0]['p_holm']
    yield 'finding', significance(workload_p), (
        'Teams replaced more players after points with more throws, more possessions or more '
        f'elapsed time (adjusted p = {workload_p:.4f} for each). Throws and possessions include both teams.'
    )
    workload = {r['joint_workload']: r for r in J['workload_tables']['joint_workload'] if r['season'] == 2026}
    light = workload['0-20 throws / 1-2 possessions']['mean_players_changed']
    heavy = workload['21+ throws / 4+ possessions']['mean_players_changed']
    yield 'p', (
        f'Teams replaced {light:.1f} players on average after a point with at most 20 throws and two '
        f'possessions. After a heavy point (21+ throws and 4+ possessions), they replaced {heavy:.1f}.'
    )
    interaction_p = J['models']['joint_workload_interaction']['workload_interaction_joint_test']['p_value']
    yield 'finding', significance(interaction_p), (
        'Across six seasons, the evidence was inconclusive on whether a heavy point changed which '
        f'lineup choices were more likely to hold (joint p = {interaction_p:.3f}).'
    )
    yield 'note', (
        'Source data come from UFA regular-season game records in ShownSpace and the preserved '
        '2026 play-by-play. The full analysis and methods are in followup_findings.md.'
    )
    yield 'page',
    yield 'h', WIND_TEAM_HEADING
    yield 'p', WIND_SUMMARY
    yield 'p', WIND_TEAM_INTRO
    yield 'team_table', *wind_team_table(), [1.62, 1.00, .96, .91, 1.17, 1.24], [0]
    yield 'note', WIND_TEAM_NOTE


def write_full_markdown(path):
    lines = []
    prefixes = {'title': '# ', 'h': '## ', 'p': ''}
    for kind, *parts in blocks():
        if kind in prefixes:
            lines.append(prefixes[kind] + parts[0])
        elif kind == 'table':
            headers, rows, _ = parts
            for row in [headers, ['---'] * len(headers), *rows]:
                lines.append('| ' + ' | '.join(str(v).replace('\n', ' ') for v in row) + ' |')
        elif kind == 'image':
            name, caption = parts
            lines.append(f'![{caption}](artifacts/followup_figures/{name})')
        elif kind == 'link':
            label, url = parts
            lines.append(f'[{label}]({url})')
        elif kind == 'page':
            continue
        lines.append('')
    path.write_text('\n'.join(lines))


def embed_report_font(doc):
    from hashlib import sha256
    from uuid import NAMESPACE_URL, uuid5
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import qn
    from lxml import etree
    import os

    locations = [(Path('/System/Library/Fonts/Supplemental'), 'Georgia.ttf', 'Georgia Bold.ttf'),
                 (Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts', 'georgia.ttf', 'georgiab.ttf')]
    for directory, regular, bold in locations:
        if (directory / regular).is_file() and (directory / bold).is_file():
            break
    else:
        return
    table = doc.part.part_related_by(RT.FONT_TABLE)
    fonts = parse_xml(table.blob)
    family = OxmlElement('w:font')
    family.set(qn('w:name'), 'Georgia')
    fonts.append(family)
    for face, filename in [('Regular', regular), ('Bold', bold)]:
        data = bytearray((directory / filename).read_bytes())
        key = uuid5(NAMESPACE_URL, sha256(data).hexdigest())
        mask = key.bytes[::-1]
        # Office stores the first 32 font bytes masked with the font key in reverse byte order.
        for i in range(32):
            data[i] ^= mask[i % 16]
        part = Part(PackURI(f'/word/fonts/Georgia{face}.odttf'),
                    'application/vnd.openxmlformats-officedocument.obfuscatedFont', bytes(data), doc.part.package)
        embedded = OxmlElement('w:embed' + face)
        embedded.set(qn('r:id'), table.relate_to(part, RT.FONT))
        embedded.set(qn('w:fontKey'), '{' + str(key).upper() + '}')
        family.append(embedded)
    table._blob = etree.tostring(fonts, encoding='UTF-8', xml_declaration=True, standalone=True)
    settings = doc.settings.element
    settings.insert_element_before(OxmlElement('w:embedTrueTypeFonts'), 'w:defaultTabStop')


def write(output_dir=HERE, figure_dir=FIG):
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.left_margin = section.right_margin = Inches(.8)
    section.top_margin = Inches(.73)
    section.bottom_margin = Inches(.71)
    section.footer_distance = Inches(.35)
    view = OxmlElement('w:view')
    view.set(qn('w:val'), 'print')
    doc.settings.element.insert(0, view)

    def face(rpr):
        fonts = rpr.find(qn('w:rFonts'))
        if fonts is None:
            fonts = OxmlElement('w:rFonts')
            rpr.insert(0, fonts)
        fonts.attrib.clear()
        for script in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
            fonts.set(qn('w:' + script), 'Georgia')

    face(doc.styles.element.xpath('./w:docDefaults/w:rPrDefault/w:rPr')[0])

    def style(name, size, line, before=0, after=0, bold=False, color='111111'):
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles['Normal']
        st = doc.styles[name]
        rpr = st.element.get_or_add_rPr()
        rpr.clear()
        face(rpr)
        st.font.size = Pt(size)
        st.font.color.rgb = RGBColor.from_string(color)
        st.font.bold, st.font.italic = bold, False
        for border in st.element.iter(qn('w:pBdr')):
            border.getparent().remove(border)
        fmt = st.paragraph_format
        fmt.space_before, fmt.space_after = Pt(before), Pt(after)
        fmt.line_spacing = Pt(line)
        fmt.widow_control = True

    style('Normal', 11.5, 16.5, after=9)
    style('Title', 21.5, 27, after=15, bold=True)
    style('Heading 1', 19, 24, after=10, bold=True, color=REPORT_BLUE)
    style('Heading 2', 14, 19, before=15, after=6, bold=True, color=REPORT_BLUE)
    style('Report lead', 11.5, 16.5, after=10, bold=True)
    style('Report note', 10.5, 15, before=8, after=9)
    style('Report footer', 9, 12)
    style('Report table', 10.5, 14)
    style('Report team table', 9.5, 12.5)
    style('Caption', 9.5, 13, before=2, after=5)
    doc.core_properties.title = 'UFA Break Runs and Substitution Decisions'
    doc.core_properties.author = 'Teddy Taussig'
    doc.core_properties.subject = 'Break runs, substitutions and next-point scoring in the UFA'

    footer = section.footer.paragraphs[0]
    footer.style = doc.styles['Report footer']
    footer.paragraph_format.tab_stops.add_tab_stop(Inches(6.90), WD_TAB_ALIGNMENT.RIGHT)
    footer.add_run('UFA break runs and substitution decisions\t')
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)

    def rule(parent, edge, color, weight):
        line = OxmlElement('w:' + edge)
        line.set(qn('w:val'), 'single')
        line.set(qn('w:sz'), str(weight))
        line.set(qn('w:color'), color)
        parent.append(line)

    def table(headers, data_rows, widths, left_columns, compact=False):
        t = doc.add_table(rows=0, cols=len(headers))
        t.autofit = False
        for col, width in zip(t.columns, widths):
            col.width = Inches(width)
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right'):
            rule(borders, edge, 'A8B8C3', 8)
        for edge in ('insideH', 'insideV'):
            rule(borders, edge, 'D9D9D9', 6)
        t._tbl.tblPr.insert_element_before(borders, 'w:tblLayout', 'w:tblCellMar', 'w:tblLook')
        margins = OxmlElement('w:tblCellMar')
        vertical_margin = '24' if compact else '72'
        for edge, twips in [('top', vertical_margin), ('bottom', vertical_margin), ('left', '72'), ('right', '72')]:
            margin = OxmlElement('w:' + edge)
            margin.set(qn('w:w'), twips)
            margin.set(qn('w:type'), 'dxa')
            margins.append(margin)
        t._tbl.tblPr.insert_element_before(margins, 'w:tblLook')
        for i, values in enumerate([headers, *data_rows]):
            row = t.add_row()
            row_props = row._tr.get_or_add_trPr()
            row_props.append(OxmlElement('w:cantSplit'))
            if i == 0:
                row_props.append(OxmlElement('w:tblHeader'))
            for j, (cell, value) in enumerate(zip(row.cells, values)):
                cell.width = Inches(widths[j])
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if j == len(headers) - 1 and j in left_columns:
                    inset = OxmlElement('w:tcMar')
                    left = OxmlElement('w:left')
                    left.set(qn('w:w'), '170')
                    left.set(qn('w:type'), 'dxa')
                    inset.append(left)
                    cell._tc.get_or_add_tcPr().insert_element_before(inset, 'w:vAlign')
                if i > 0:
                    shading = OxmlElement('w:shd')
                    shading.set(qn('w:val'), 'clear')
                    shading.set(qn('w:fill'), TABLE_ROW_TINT if i % 2 == 0 else 'FFFFFF')
                    cell._tc.get_or_add_tcPr().insert_element_before(shading, 'w:tcMar', 'w:vAlign')
                para = cell.paragraphs[0]
                para.style = 'Report team table' if compact else 'Report table'
                para.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_columns else WD_ALIGN_PARAGRAPH.RIGHT
                run = para.add_run(str(value))
                run.bold = i == 0 or value == 'Significant'
                if i == 0:
                    run.font.color.rgb = RGBColor.from_string('000000')

    styles = {'title': 'Title', 'h': 'Heading 2', 'p': 'Normal',
              'lead': 'Report lead', 'note': 'Report note'}
    new_page = False
    for kind, *parts in brief_blocks():
        if kind == 'page':
            new_page = True
        elif kind in styles:
            para = doc.add_paragraph(parts[0], style='Heading 1' if new_page else styles[kind])
            if new_page:
                para.paragraph_format.page_break_before = True
                new_page = False
        elif kind == 'finding':
            status, statement = parts
            para = doc.add_paragraph()
            marker = para.add_run(status + '  ·  ')
            marker.bold = True
            para.add_run(statement)
        elif kind in ('table', 'team_table'):
            table(*parts, compact=(kind == 'team_table'))
        elif kind == 'image':
            filename, caption = parts
            para = doc.add_paragraph()
            para.paragraph_format.keep_with_next = True
            para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.space_after = Pt(0)
            run = para.add_run()
            run.add_picture(str(figure_dir / filename), width=Inches(6.90))
            run._r.xpath('.//wp:docPr')[0].set('descr', 'First through fourth consecutive break rates by UFA season, 2021–2026.')
            doc.add_paragraph(caption, style='Caption')

    embed_report_font(doc)
    doc.save(output_dir / 'UFA_Break_Run_Followup_Results.docx')
    write_full_markdown(output_dir / 'followup_findings.md')
    print('Saved the shareable Word document and the full Markdown report.')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--figures',action='store_true');a=parser.parse_args()
    figures() if a.figures else write()
