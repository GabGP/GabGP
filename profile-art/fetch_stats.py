"""Fetch contribution stats for the footer from the GitHub GraphQL API.

Needs GITHUB_TOKEN in the environment (the Actions token is enough for public data)
and the GitHub login as the first argument. Prints JSON: total, week, days30.
"""
import json
import os
import sys
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def summarize(calendar):
    days = sorted((d['date'], d['contributionCount'])
                  for w in calendar['weeks'] for d in w['contributionDays'])
    counts = [c for _, c in days]
    return {
        'total': calendar['totalContributions'],
        'week': sum(counts[-7:]),
        'days30': counts[-30:],
    }


def fetch(login, token):
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'login': login}}).encode(),
        headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json',
                 'User-Agent': 'profile-art'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if 'errors' in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data['data']['user']['contributionsCollection']['contributionCalendar']


if __name__ == '__main__':
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('GITHUB_REPOSITORY_OWNER')
    print(json.dumps(summarize(fetch(login, os.environ['GITHUB_TOKEN']))))
