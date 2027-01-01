"""Record a demo approval. It is not a review, and says so in the project record.

For the bundled example only. A real episode uses `r2v approve`, typed by a person.
"""
import sys

from r2v import pipeline
from r2v.core.approvals import record
from r2v.core.project import Project

project = Project.open(sys.argv[1])
record(project, pipeline.open_store(project), sys.argv[2], "DEMO - not reviewed by a person")
print(f"demo approval recorded for {sys.argv[2]} (no person reviewed it)")
