# Setup (about 15 minutes)
1. Create a public GitHub repository and upload everything here, including the .github folder.
2. In Google Account, turn on 2-Step Verification and create an "App password".
3. Repo Settings > Secrets and variables > Actions: add MAIL_USER (your Gmail), MAIL_PASS (app password), MAIL_TO (where alerts go).
4. Settings > Pages: deploy from branch main, folder /docs. That is your website.
5. Actions tab > check > Run workflow. A green tick means it worked.

# Limits
- Not tested against live NSE. NSE often blocks cloud servers; if the run fails with 401/403, run checker.py from your own PC or an Indian server.
- NSE only (no BSE). Runs about every 10 minutes; GitHub can delay it.
- "Big news": tender buybacks, or orders >= 10% of yearly revenue, from companies passing every check in strict.py. Banks and lenders are usually skipped. Promoter pledge, governance and NSE surveillance lists are NOT checked.
- Market holidays are not accounted for: buy earlier if in doubt.
