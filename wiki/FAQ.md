# FAQ

**Is this GISAgentBench?**
No. It borrows the paper's approach: practitioner tasks, exact answers and strict scoring. The
tasks are new, and the project isn't affiliated with the paper's authors.

**Why are the answers public? Won't models train on them?**
Probably, which is why these 13 tasks are called a dev set. They let anyone check a harness and
the grader. A hidden test set is on the [[Roadmap]].

**Why test agent products instead of models in one harness?**
Because that's how people use them. The trade-off is that a result mixes the model with the
product's tools and prompts. A fixed-toolkit harness would separate the two and is a welcome
contribution.

**Can I run it on Linux or macOS?**
The scripts are plain Python, and `scripts/run.py` holds the platform-specific parts. Changes
are welcome.

**I don't do GIS every day. Can I help?**
Yes. Tasks that someone outside a GIS team would ask are some of the most useful. So are
reports of prompts that could be read two ways.

**Who's behind it?**
Brian Busch started it as a personal project on public data. It isn't affiliated with any
employer. Claude models helped build it and are also among the agents tested, so outside
review matters.
