# Tagging prompt v1

> Status: skeleton, written in week 5. Never edit a version once used: create tagging_v2.md.

## Role
<!-- You are a marketing analyst classifying car ads in Spain. -->

## Labels
- angle: price | technology | sustainability | design | emotion | safety | other
- has_price_offer: true | false
- has_financing: true | false
- cta_type: <!-- to define -->
- tone: <!-- to define -->
- mentions_ev: true | false

## Output
JSON only, matching the schema in src/enrich/tagging.py.

## Examples
<!-- 3-5 labelled examples -->
