# Evidence review protocol

Use the frozen proposal text, expected issues and one-to-one matching rules in workflow_rubric.md. Review semantic support separately. A finding can match an issue yet include an unsupported remedy.

- For the 30 synthetic examples compare the support field with the reference label. Fully supported means all material details follow from the supplied passage. Partially supported means at least one follows and at least one is missing. Contradicted requires an incompatible statement. Unsupported means the passage gives no basis. A missing passage is unverified by construction. Report the latter separately. The examples do not have independent labels for the two other booleans.
- For live audits, inspect the actual passage by stable chunk ID and compare it to the cited recommendation. Count an accurate citation when the passage directly backs at least one material part of the action for the relevant technology. A heading, contents page or topic match is insufficient. Score each citation once. The proposal determines whether a recommendation applies, which is a separate question from whether a manual describes that practice.
- For a strict recommendation-level faithfulness proxy, require the union of the supplied citations to support every material technical detail of the recommendation. Exclude uncited recommendations and report coverage. This proxy doesn't measure the faithfulness of all claims in a report.
- Compare mode results on identical subsets. Include failures in the expected issue denominator. Separate original failures from retrials. Use null when no denominator is available. This is a developer review without independent adjudication.

## Phase 5 retrospective review

| Mode | Case | Chunk suffixes in citation order | Accurate per citation | Fully backed recommendation | Reason |
| --- | --- | --- | --- | --- | --- |
| Basic single | sessions | 0bacac7d, f689d42e | yes, yes | yes | Secure flag and HTTPS including HSTS |
| Basic single | lookup | 9d5b6bb9, 05ba49c4 | yes, yes | no | Indexing and ANALYZE are covered, specific B-tree choice is missing |
| Basic specialists | sessions | 4ea89d68 | no | no | General introduction only |
| Basic specialists | lookup | 9d5b6bb9 | yes | no | Index benefit only, no specific tree or plan verification |
| Basic specialists | budget | af21dc5c | no | no | PostgreSQL contents page for a static host recommendation |
| Basic specialists | budget | 64e2efc1 | yes | no | Built-in framework guidance, no demonstrated need for sessions in this design or precise storage instructions |
| Basic specialists | control | e502acbf | yes | no | Scoped secrets access guidance, no requirement to limit access exclusively to CI/CD |
| Basic specialists | control | bc64f746 | no | no | PostgreSQL archiving introduction for a CDN recommendation |
