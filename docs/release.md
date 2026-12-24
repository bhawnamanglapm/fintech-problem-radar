# Releasing and rolling back (F12.3, F12.4)

Every push to `main` goes live: Render deploys each new commit (`autoDeployTrigger: commit` in `render.yaml`). This
page covers the checks that run first, how to take down one bad finding, and how to go back to the previous
version.

## The checks (F12.3)

`.github/workflows/ci.yml` runs on every pull request and every push to `main`, in one job called **Tests and
build**:

1. Frontend: type check, lint and build.
2. Backend tests (`backend/tests`), against a server started on the runner with a MongoDB 9.0 database.
3. Browser journeys (`tests/e2e`) in Chrome: a visitor, a subscriber and an editor.

It costs nothing. The AI and email keys are empty, and the tests block any request that leaves the runner. A run
takes about the time the tests take locally, plus installing packages.

The two paid tests (`test_claims_live.py`, marked `paid`) never run in CI.

### Require the checks (a repository admin step)

Until this is set, CI only reports. A pull request can still be merged when it fails.

1. Let CI run once, for example by opening a pull request. GitHub lists a check only after it has run.
2. On GitHub, open the repository's **Settings > Branches** and add a branch protection rule for `main`.
3. Turn on **Require a pull request before merging** and **Require status checks to pass before merging**.
4. Under the status checks, search for **Tests and build** and add it.
5. Save.

From then on, changes reach `main` through a pull request that has passed. GitHub still lets repository admins
push past the rule unless you also turn on **Do not allow bypassing the above settings**.

## Take down one bad finding (F12.4b)

Use this for a wrong or harmful finding. It doesn't need a release.

1. Sign in as an editor and open **Admin > Review**.
2. Open the **Published** tab and choose the finding.
3. Choose **Withdraw**, write the reason, and confirm.

The finding leaves the board, its page, the counts and the next email at once. The withdrawal and its reason are
kept in the finding's history.

The editor browser test (`tests/e2e/test_journeys.py`) does this and fails if it takes over 5 minutes. On
2026-12-24 a scripted run took 3.3 seconds from opening the review page to the finding being gone from the public
API. A person reading the finding and writing a reason will take longer, but most of the 5 minutes is left for that.

## Go back to the previous version (F12.4c)

There are two ways. Use the first to stop the harm quickly. Use the second to make the fix last.

### 1. Roll back on Render (minutes, no rebuild)

From Render's rollback page (render.com/docs/rollbacks, read 2026-12-24):

1. In the Render Dashboard, open the service and go to its **Deploys** page.
2. Find the last good deploy and click **Rollback** next to it.
3. Confirm with **Rollback to this deploy**.

Render starts a new deploy from that deploy's saved build, so it doesn't build again. If the rollback fails, the
version that was live stays live.

Check these before and after:

- **Automatic deploys are turned off by the rollback**, so the next push to `main` won't redeploy the bad version.
  Turn them back on in the service's **Settings** once the fix is on `main` (step 2 below).
- **The environment variables come back as they were at that deploy.** If you changed a key since, for example
  after a leak, check the live service still has the new key.
- **Not everything goes back.** The instance type, scaling and custom domains stay as they are now. Render keeps
  only recent builds: on the free plan, a build can be used for 7 days, unless it is the one live. If the
  **Rollback** button is greyed out, that build is gone; use step 2.
- **The database is not rolled back.** See "If the data went wrong" below.

### 2. Revert the change in git (lasting)

Undo the bad commit with a new commit, so `main` holds the good code again:

```
git checkout main
git pull
git log --oneline -10          # find the bad commit
git revert <bad-commit>        # for a merged pull request: git revert -m 1 <merge-commit>
git push
```

On a protected `main`, push the revert to a branch and open a pull request instead. CI checks it like any other
change.

When the revert reaches `main`, Render deploys it. If you rolled back on Render first, turn automatic deploys back on
in the service's **Settings** first, or start a deploy by hand from the service's page.

`git revert` keeps the history, so nothing is lost. Use it rather than `git reset` and a force push.

**Tested:** on 2026-12-24, in a throwaway copy of this repository, reverting one bad commit and reverting a merged
branch with `-m 1` both left the code exactly as it was before the bad change. The Render rollback
was tried on the live site on 2026-12-25: going back one deploy (de1cb1c to 2e4d831) was live in under a minute, the
home page, live board, admin page and database all worked, automatic deploys were turned back on, and the latest
version was then redeployed.

### If the data went wrong

Going back to old code does not undo changes to the database. To be able to undo those:

- Before a release that changes how data is stored, take a backup:
  `cd backend` then `.venv\Scripts\python backup.py dump` (see [operations.md](operations.md#backups)).
- `backup.py restore` only writes into an empty database. Restore into a new database, check it, then point
  `MONGO_URL` / `DB_NAME` at it.

## Before each release

- [ ] CI passed on the pull request.
- [ ] If the release changes stored data: a fresh backup exists.
- [ ] After the deploy: `/api/health` says `ok`, the board loads, and **Admin** shows no new alerts.
- [ ] You know the last good deploy on Render's **Deploys** page, in case you need to roll back.
