# Put Nadir on GitHub

Target repository: <https://github.com/Deffult/Nadir>

This folder is already a git repository: every file is committed on `main` and the history is inside it. You do not need `git init`, `git add` or `git commit`.

You need Git installed (check with `git --version`) and a token, because GitHub no longer accepts your account password on the command line. Make one at <https://github.com/settings/tokens>: **Generate new token (classic)**, tick **repo**, generate, and copy it. It starts with `ghp_`. Keep it private; it does not go in this folder.

## The normal case: the GitHub repository is empty

Open Terminal and paste these three lines, then press Enter:

```bash
cd ~/Downloads/Nadir
git remote add origin https://github.com/Deffult/Nadir.git
git push -u origin main
```

Change the first line if you unzipped the folder somewhere else. When Git asks, the username is `Deffult` and the password is the token. Nothing appears as you paste it; that is normal.

## The other case: GitHub created a README when you made the repository

Then GitHub holds one commit your folder does not, and the push above is rejected. That README is empty boilerplate, so replace it:

```bash
cd ~/Downloads/Nadir
git remote add origin https://github.com/Deffult/Nadir.git
git push --force -u origin main
```

If step one already added the remote, the second line prints "remote origin already exists"; ignore it and run the third. Only force-push while the repository contains nothing but that generated README.

When it finishes, open <https://github.com/Deffult/Nadir> and you should see the files.
