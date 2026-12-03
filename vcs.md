# Version control

- before any vcs action (show changes or history, read repo status, list
  ignored or conflicted files), find out which vcs backs the repo
- assume jujutsu first, fall back to git only when the repo is not a jj repo
- in a jj repo, describe the change before working on it with
  `jj describe -m '<msg>'`, then close it with `jj commit -m '<msg>'` or
  `jj new`
- split a change with `jj split` whenever it holds more than one atomic unit
