"""Fetch contribution stats for the header and footer from the GitHub GraphQL API.

Needs GITHUB_TOKEN in the environment (the Actions token is enough for public data)
and the GitHub login as the first argument. Prints JSON: total, week,
commits (this week, commits only), days30.
"""
import datetime
import json
import os
import sys
import urllib.request

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    thisWeek: contributionsCollection(from: $from, to: $to) { totalCommitContributions }
  }
}
"""


def summarize(user):
    calendar = user['contributionsCollection']['contributionCalendar']
    days = sorted((d['date'], d['contributionCount'])
                  for w in calendar['weeks'] for d in w['contributionDays'])
    counts = [c for _, c in days]
    return {
        'total': calendar['totalContributions'],
        'week': sum(counts[-7:]),
        'commits': user['thisWeek']['totalCommitContributions'],
        'days30': counts[-30:],
    }


def fetch(login, token):
    now = datetime.datetime.now(datetime.timezone.utc)
    start = (now - datetime.timedelta(days=6)).replace(hour=0, minute=0, second=0)  # today and the 6 days before
    variables = {'login': login, 'from': start.strftime('%Y-%m-%dT%H:%M:%SZ'), 'to': now.strftime('%Y-%m-%dT%H:%M:%SZ')}
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': variables}).encode(),
        headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json',
                 'User-Agent': 'profile-art'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if 'errors' in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data['data']['user']


if __name__ == '__main__':
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('GITHUB_REPOSITORY_OWNER')
    print(json.dumps(summarize(fetch(login, os.environ['GITHUB_TOKEN']))))
