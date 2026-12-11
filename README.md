<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# CPSA protocol repair data

Release data for *Large Language Models to Improve Cryptographic Protocols*,
including protocols, goals, analyses from the Cryptographic Protocol Shapes
Analyzer (CPSA), and repair suggestions.

**Authors:** Lauren Brandt, Andres Molina-Markham, Paul D. Rowe, and Antonia
Januszewicz — The MITRE Corporation.

The datasets are distributed as SQLite databases.
Downloading and inspecting the data does not require installing CPSA Assistant.

## Related repositories

These three repositories accompany *Large Language Models to Improve Cryptographic Protocols*:

| Repository | Contents |
| --- | --- |
| [cpsa-assistant](https://github.com/mitre/cpsa-assistant) | Protocol repair prompts, evaluation, dataset generation, reward, and score. |
| [cpsa-ow-models](https://github.com/mitre/cpsa-ow-models) | GRPO and supervised fine-tuning of open-weight models, with model serving instructions. |
| [cpsa-assistant-data](https://github.com/mitre/cpsa-assistant-data) | SQLite datasets: Seeds, payload augmentations, and interleaving augmentations. |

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

## Datasets

| Dataset | Distributed file | Description |
| --- | --- | --- |
| Seeds | `datasets/seeds/protocol_seeds.db` | Seed protocols, goals, CPSA analyses, and repair suggestions. |
| Payload augmentations | `datasets/augmentations/protocol_augmentations.db` | Seed protocols augmented by modifying message payloads. |
| Interleaving augmentations | `datasets/interleavings/protocol_interleavings.db.gz` | Protocols augmented by interleaving pairs of seed protocols. Distributed compressed through Git LFS. |

Both payload augmentations and interleavings are augmentation datasets derived
from the seed protocols.

## Download and extract

Install [Git LFS](https://git-lfs.com/) before cloning to download the compressed
interleavings database. On macOS with Homebrew:

```bash
brew install git-lfs
```

Then run:

```bash
git lfs install
git clone https://github.com/mitre/cpsa-assistant-data.git
cd cpsa-assistant-data
git lfs pull
gzip -dk datasets/interleavings/protocol_interleavings.db.gz
```

If you already cloned the repository, run `git lfs install` and `git lfs pull`
inside your checkout before extracting. The extraction keeps the `.gz` archive
and creates `protocol_interleavings.db` beside it. Allow approximately 7 GB of
additional disk space for the extracted database. Open and configure the extracted
`.db` file, rather than the compressed archive. Do not commit the extracted copy.

## Inspect the databases

The `.db` files are SQLite databases. Open them with
[DB Browser for SQLite](https://sqlitebrowser.org/) to browse the `protocols`,
`queries`, and `suggestions` tables.

Alternatively, use the SQLite command-line tool from this repository's root:

```bash
sqlite3 -readonly datasets/seeds/protocol_seeds.db
```

List the tables, view the protocol schema, and inspect a few protocols:

```sql
.tables
.schema protocols
SELECT id, name FROM protocols LIMIT 5;
.quit
```

Replace the database path to inspect either augmentation dataset. For evaluation
or dataset generation, configure the paths in
[CPSA Assistant](https://github.com/mitre/cpsa-assistant); manual database
inspection is not required.

## Use the datasets

After downloading and extracting the databases, set their locations in your
[CPSA Assistant](https://github.com/mitre/cpsa-assistant) workspace's
`config/databases.toml`:

```toml
[databases]
seeds = "/absolute/path/to/cpsa-assistant-data/datasets/seeds/protocol_seeds.db"
payload_augs = "/absolute/path/to/cpsa-assistant-data/datasets/augmentations/protocol_augmentations.db"
interleavings = "/absolute/path/to/cpsa-assistant-data/datasets/interleavings/protocol_interleavings.db"
```

You can also generate payload augmentations and interleavings from Seeds using
the [CPSA Assistant dataset workflows](https://github.com/mitre/cpsa-assistant/tree/main/docs/datasets).
Interleaving generation and CPSA validation can take a long time; the workflow
separates these stages so they can be run independently. Those guides also cover
construction and sampling details. For training models with these datasets, see
[cpsa-ow-models](https://github.com/mitre/cpsa-ow-models).
