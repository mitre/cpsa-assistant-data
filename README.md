<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# CPSA protocol repair data

Release data for *Large Language Models to Improve Cryptographic Protocols*,
including protocols, goals, analyses from the Cryptographic Protocol Shapes
Analyzer (CPSA), and repair suggestions.

**Authors:** Lauren Brandt, Andres Molina-Markham, Paul D. Rowe, and Antonia
Januszewicz — The MITRE Corporation.

This directory is a standalone project: the exporter requires only Python 3.10
or newer and its standard library, without installing `cpsa-assistant` or CPSA.

## Notice

This was produced for the U.S. Government under Basic Contract No.
W56KGU-18-D-0004, and is subject to the Rights in Noncommercial Computer
Software and Noncommercial Computer Software Documentation Clause 252.227-7014
(FEB 2012).

Unless required by applicable law or agreed to in writing, software distributed
under the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.

©2026 The MITRE Corporation. All Rights Reserved. Approved for Public release. Distribution unlimited. Case 26-2464.

This project contains content developed by The MITRE Corporation. If this code is used in a deployment or embedded within another
project, it is requested that you send an email to opensource@mitre.org in order
to let us know where this software is being used.

## Export a database

From this project directory:

```bash
python3 export_dataset.py --db /path/to/protocol_seeds.db
```

The exporter opens the source read-only and creates a consistent SQLite backup,
including committed data from a write-ahead log if present. It exports that
snapshot to the following layout:

```text
datasets/seeds/
  protocol_seeds.db
  schema.sql
  manifest.json
  datapoints/
    p1-g1-s1.json
    ...
```

Choose a different destination with `--output /path/to/release-directory`.
The snapshot is always named `protocol_seeds.db`, matching the Seeds release.

The exporter refuses an existing destination by default. To regenerate a release:

```bash
python3 export_dataset.py --db /path/to/protocol_seeds.db --replace
```

`--replace` replaces the entire generated destination, including any manual
edits inside it, only after the new export succeeds. It accepts only a directory
whose manifest identifies this exporter. Keep the source database and any
unrelated files outside that destination.

## What is in each data-point file?

The paper defines a data point as **(p, g, a, a_c, s)**. Each JSON file contains:

| JSON section | Paper components and stored fields |
| --- | --- |
| `protocol` | `p`: every column of the linked `protocols` row, including `defprotocol`, name, and provenance. |
| `goal` | `g`, `a`, and `a_c`: every column of the linked `queries` row, including `defgoal`, `cpsa_analysis`, and `shapes`. |
| `suggestion` | `s`: every column of one `suggestions` row, including edits in `modify_protocol`, type, rationale, reward, and score. |

There is **one file per suggestion**, with its associated protocol, goal, and
analyses repeated as needed. Multiple goals per protocol and multiple suggestions
per goal are retained. The filename includes the source protocol, goal, and
suggestion IDs; IDs remain stable when those source IDs are retained.

`shapes` and `modify_protocol` are decoded from SQLite JSON text into JSON arrays.
Nulls remain null. All other column values are retained, including original CPSA
text, timestamps, IDs, and stored numeric metrics. The SQLite snapshot retains
the original serialized JSON text as well. This exporter does not run CPSA,
regenerate analyses, recompute metrics, or filter on reward or score.

All protocol and goal rows remain in the SQLite snapshot, including those
without suggestions. Such rows do not produce complete data-point JSON files.
Invalid JSON, missing required schema fields, integrity failures, and orphaned
goal or suggestion references stop the export rather than silently omitting data.

`manifest.json` records row counts, the data-point file list, and SHA-256 checksums
for each JSON file, the SQLite snapshot, and the schema. It records only the
source filename, not the source machine's absolute path.

Each data-point JSON file and the manifest include a `_copyright` field. The
schema has a SQL copyright comment. The SQLite snapshot's contents, schema,
metrics, and protocol text remain unchanged. License and notice files are kept
at the project root: see [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Use the released data

Download or clone this project, then point your `cpsa-assistant` workspace's
`config/databases.toml` at the snapshot:

```toml
[databases]
seeds = "/absolute/path/to/data-for-release/datasets/seeds/protocol_seeds.db"
```

JSON files allow inspection and reuse without SQLite tooling. The database can
be used directly by the existing evaluation and generation commands.

## Contributions and reproducibility

The SQLite snapshot is the source for this initial export; JSON files are an
export for inspection and review. This script is **one-way**: editing a JSON file
does not update SQLite. A future contribution workflow that accepts JSON edits
will need an importer and validation before rebuilding the release database.

For now, submit a changed source database together with regenerated JSON files
so reviewers can inspect the data changes. Regenerate the complete export using
the command above and include the updated manifest. Preserve an unchanged,
versioned snapshot for reproducing the paper; publish later additions under a
new dataset version. The exporter preserves existing validation results but does
not independently establish that contributed repairs are correct.

Run the exporter checks with:

```bash
python3 -m unittest discover -s tests -v
```

The release status above is retained from the source project. Confirm the
distribution status before publishing this project externally.
