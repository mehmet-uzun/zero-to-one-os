# Wiki and notes adapter

- Prefer the vendor CLI when installed, else REST. Authenticate with an integration token from the environment (never on the command line). The integration must be shared with each page or database it touches, otherwise the API answers 404.
- Send the API version header the vendor requires. In the 2025 API version "databases" are data sources: query with the data source id, create pages with the database id.
- Read pages as markdown (`GET /v1/pages/{id}/markdown`) instead of block JSON; create a page with a `markdown` field; update with `PATCH /v1/pages/{id}/markdown`. Fall back to the blocks endpoints when structure matters.
- Property shapes: title `{"title":[{"text":{"content":"..."}}]}`, select `{"select":{"name":"..."}}`, date `{"date":{"start":"2026-01-15"}}`, relation `{"relation":[{"id":"..."}]}`.
- File upload over REST is three steps: create the upload, send bytes to the returned URL, reference the upload id.
- Rate limit about 3 requests per second; the API cannot set database view filters.
- Before overwriting a page, read it and show the diff; read back after writing.
