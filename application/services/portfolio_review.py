"""Comparison only. Never change the stored portfolio indicator."""
from collections import defaultdict
from math import log2
from application.services.metrics_engine import _date


def relevance(repo, indicator):
    skills = {e['skill_id'] for e in repo.get('evidence', [])}
    requirements = indicator['matched'] + indicator['missing']
    weights = {s['skill_id']: 1.5 if s['priority']=='Mandatory' else 1.0 for s in requirements}
    return sum(weights.get(k,0) for k in skills)/(sum(weights.values()) or 1)


def stars(repo):
    return max(0,int(repo.get('stars_count') or 0))


def ordered_repos(repos, indicator):
    def rank(repo):
        pushed = _date(repo.get('last_pushed_at'))
        return (relevance(repo,indicator),stars(repo),pushed.isoformat() if pushed else '')
    return sorted(repos,key=rank,reverse=True)


def comparison_languages(analysis):
    # Both frequency and mean share use the same repository weights.
    # Their common denominator cancels when normalizing the final bars.
    scores = defaultdict(float)
    for repo in analysis['repositories']:
        if repo.get('fork'):
            continue
        amounts = defaultdict(int)
        for row in repo.get('languages', []):
            amounts[row['language_name']] += max(0,int(row['byte_count']))
        total = sum(amounts.values())
        if not total:
            continue
        # At most +50% for matching skills and +25% for stars (cap at 31).
        weight = 1 + .5*relevance(repo,analysis['indicator']) + .05*min(5,log2(1+stars(repo)))
        for name, count in amounts.items():
            if count:
                share = count/total
                scores[name] += weight*(.6*(share>=.05) + .4*share)
    denominator = sum(scores.values())
    return [dict(language_name=name,language_percentage=100*value/denominator)
            for name,value in sorted(scores.items(),key=lambda pair:(-pair[1],pair[0]))]
