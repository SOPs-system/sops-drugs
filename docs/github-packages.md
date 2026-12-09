# Publishing and importing Sops.Drugs from GitHub Packages

## Publish

Publishing is performed by `.github/workflows/ci.yml` when a tag matching `v*` is pushed:

```powershell
git tag v0.1.0
git push origin v0.1.0
```

The workflow uses the automatic `GITHUB_TOKEN` and requests only `packages: write` for the publishing job. No personal access token is stored in the repository.

## Make the package public

The workflow publishes packages, but it cannot force public visibility. After the first tagged workflow succeeds:

1. Open the public repository: <https://github.com/SOPs-system/SOPs.Drugs>.
2. Open **Packages** and select `Sops.Drugs`.
3. Open **Package settings**.
4. In **Danger Zone**, choose **Change package visibility**.
5. Select **Public** and confirm.
6. Repeat for `Sops.Drugs.Cli` if the CLI package should also be public.

Visibility is a GitHub account/organization setting and requires repository or package administration rights.

## Import from GitHub Packages

The public feed URL is:

<https://nuget.pkg.github.com/SOPs-system/index.json>

Once package visibility is public, consumers can add that feed and install the package:

```powershell
dotnet nuget add source `
  "https://nuget.pkg.github.com/SOPs-system/index.json" `
  --name github-sops `
  --username YOUR_GITHUB_USERNAME `
  --password YOUR_GITHUB_TOKEN `
  --store-password-in-clear-text
```

Then install the library:

```powershell
dotnet add package Sops.Drugs `
  --source github-sops `
  --version 0.1.0
```

Or install the CLI tool:

```powershell
dotnet tool install --global Sops.Drugs.Cli `
  --add-source "https://nuget.pkg.github.com/SOPs-system/index.json" `
  --version 0.1.0
```

## Sources used by the project

- [`mahmoudfalous/eg-drugs`](https://github.com/mahmoudfalous/eg-drugs) — Egyptian pharmaceutical source dataset; its README documents CC BY 4.0 data licensing and attribution.
- [`karem505/egyptian-drug-database`](https://github.com/karem505/egyptian-drug-database) — Egyptian CSV/JSON source dataset; its README documents CC0-1.0 data licensing.
- [`Sop.Server`](https://github.com/SOPs-system/Sop.Server) — target export ecosystem and Sop.Server-compatible envelope context.
- [`JSON Schema`](https://json-schema.org/) — schema specification used by the embedded export schema.
- [`GitHub Packages NuGet documentation`](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-nuget-registry) — package publishing and consumption reference.
- [`Microsoft .NET documentation`](https://learn.microsoft.com/dotnet/) — SDK, NuGet, library, and CI references.

The source snapshots are not proof of clinical accuracy. The package preserves uncertainty and should not be used as a substitute for current Egyptian Drug Authority or licensed-pharmacist verification.

Do not commit GitHub tokens, NuGet credentials, or user-level NuGet configuration files.
