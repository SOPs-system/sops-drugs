# Sops.Drugs.Cli

`sops-drugs` is the command-line tool for generating Sop.Server-compatible pharmaceutical catalogue exports with the `Sops.Drugs` library.

## Usage

```powershell
sops-drugs build `
  --primary <primary.csv> `
  [--secondary <secondary.csv>] `
  [--output <directory>] `
  [--format json|csv|both] `
  [--sample-size <n>]
```

The tool does not download source data, modify remote repositories, or invent missing pharmaceutical values. Source snapshots must be supplied by the caller.
