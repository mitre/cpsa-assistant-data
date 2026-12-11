<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# CPSA protocol repair data

Release data for *Large Language Models to Improve Cryptographic Protocols*,
including protocols, goals, analyses from the Cryptographic Protocol Shapes
Analyzer (CPSA), and repair suggestions.

**Authors:** Lauren Brandt, Andres Molina-Markham, Paul D. Rowe, and Antonia
Januszewicz — The MITRE Corporation.

The datasets are provided as SQLite databases and individual JSON files.
Downloading and inspecting the data does not require installing CPSA Assistant.

## Related repositories

These three repositories accompany *Large Language Models to Improve Cryptographic Protocols*:

| Repository | Contents |
| --- | --- |
| [cpsa-assistant](https://github.com/mitre/cpsa-assistant) | Protocol repair prompts, evaluation, dataset generation, reward, and score. |
| [cpsa-ow-models](https://github.com/mitre/cpsa-ow-models) | GRPO and supervised fine-tuning of open-weight models, with model serving instructions. |
| [cpsa-assistant-data](https://github.com/mitre/cpsa-assistant-data) | Released Seeds SQLite database and individual JSON data points. |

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

## Dataset contents

The current release contains Seeds:

```text
datasets/seeds/
  protocol_seeds.db
  schema.sql
  manifest.json
  datapoints/
    *.json
```

The SQLite database and JSON files provide two representations of the same data.
`schema.sql` describes the database tables; `manifest.json` records row counts,
file names, and SHA-256 checksums for the database, schema, and JSON files.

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
the original serialized JSON text as well. Analyses, rewards, and scores are
provided as stored in the source database.

All protocol and goal rows remain in the SQLite snapshot, including those
without suggestions. Such rows do not produce complete data-point JSON files.

Each data-point JSON file and the manifest include a `_copyright` field. The
schema has a SQL copyright comment. The SQLite snapshot's contents, schema,
metrics, and protocol text remain unchanged. License and notice files are kept
at the project root: see [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Use the released data

Clone the public data repository:

```bash
git clone https://github.com/mitre/cpsa-assistant-data.git
```

Install and configure [CPSA Assistant](https://github.com/mitre/cpsa-assistant), then
point its workspace's `config/databases.toml` at the downloaded snapshot:

```toml
[databases]
seeds = "/absolute/path/to/cpsa-assistant-data/datasets/seeds/protocol_seeds.db"
```

This repository currently includes Seeds. Generate Augmentations and Interleavings
with the [CPSA Assistant dataset workflows](https://github.com/mitre/cpsa-assistant/tree/main/docs/datasets).
For model training, see [cpsa-ow-models](https://github.com/mitre/cpsa-ow-models).

JSON files allow inspection and reuse without SQLite tooling. The database can
be used directly by the existing evaluation and generation commands.
