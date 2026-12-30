# GraphQL schema design patterns

Worked SDL patterns behind the rules in the SKILL. Names are examples.

## Modular schema

One file per domain module; each extends the root types.

```graphql
# user.graphql
type User implements Node {
  id: ID!
  email: String!
  name: String!
  posts(first: Int = 20, after: String): PostConnection!
}

extend type Query {
  user(id: ID!): User
  users(first: Int = 20, after: String, filter: UserFilter): UserConnection!
}

extend type Mutation {
  createUser(input: CreateUserInput!): CreateUserPayload!
}

# post.graphql
type Post implements Node {
  id: ID!
  title: String!
  author: User!
}

extend type Query {
  post(id: ID!): Post
}
```

## Nullability

```graphql
type User {
  id: ID!             # always present
  email: String!      # required attribute
  phone: String       # may be absent
  posts: [Post!]!     # list always present, items never null
  tags: [String!]     # list itself may be null, items never null
  recommendations: [Product!]   # from another service: nullable so its failure does not null the whole User
}
```

## Interfaces and global lookup

```graphql
interface Node {
  id: ID!
}

type User implements Node { id: ID!  email: String! }
type Post implements Node { id: ID!  title: String! }

type Query {
  node(id: ID!): Node
}
```

## Unions for heterogeneous results

```graphql
union SearchResult = User | Post | Comment

type Query {
  search(query: String!, first: Int = 20): [SearchResult!]!
}

# client
query {
  search(query: "graphql") {
    __typename
    ... on User { name }
    ... on Post { title }
    ... on Comment { text author { name } }
  }
}
```

## Input types

```graphql
input CreateUserInput {
  email: Email!
  name: String!
  profile: ProfileInput
}

input ProfileInput {
  bio: String
  website: URL
}

input UpdateUserInput {
  name: String          # all optional: only provided fields change
  profile: ProfileInput
}

type Mutation {
  updateUser(id: ID!, input: UpdateUserInput!): UpdateUserPayload!
}
```

## Pagination

Relay connection (default for growable lists):

```graphql
type UserConnection {
  edges: [UserEdge!]!
  pageInfo: PageInfo!
  totalCount: Int        # opt-in; see performance.md
}

type UserEdge {
  node: User!
  cursor: String!
}

type PageInfo {
  hasNextPage: Boolean!
  hasPreviousPage: Boolean!
  startCursor: String
  endCursor: String
}

type Query {
  users(first: Int, after: String, last: Int, before: String): UserConnection!
}
```

Resolver outline: decode `after`, fetch `first + 1` rows ordered by a stable key, set `hasNextPage` from the extra row, return `first` edges with encoded cursors and `endCursor` from the last edge. Clamp `first` to the documented maximum.

Offset style only for small, bounded admin lists:

```graphql
type UserPage {
  items: [User!]!
  total: Int!
  page: Int!
  pageSize: Int!
}
```

## Mutation payloads

Payload with errors:

```graphql
type CreatePostPayload {
  post: Post
  errors: [UserError!]!
}

type UserError {
  field: [String!]      # path to the input field, null for form-level errors
  message: String!
  code: UserErrorCode!
}

enum UserErrorCode {
  VALIDATION_ERROR
  CONFLICT
  NOT_FOUND
}
```

Result union:

```graphql
type CreateUserSuccess { user: User! }
type ValidationError { field: String!  message: String! }
type ConflictError { message: String!  existingId: ID! }

union CreateUserResult = CreateUserSuccess | ValidationError | ConflictError

type Mutation {
  createUser(input: CreateUserInput!): CreateUserResult!
}
```

Optional `clientMutationId` in input and payload lets clients correlate optimistic updates.

Batch mutation with per-item results:

```graphql
input BatchCreateUsersInput { users: [CreateUserInput!]! }

type BatchCreateUsersPayload {
  results: [CreateUserItemResult!]!
  successCount: Int!
  errorCount: Int!
}

type CreateUserItemResult {
  index: Int!
  user: User
  errors: [UserError!]!
}
```

Cap the batch size in the resolver and in the cost budget.

## Arguments: filtering, sorting, search

```graphql
type Query {
  posts(
    first: Int = 20
    after: String
    status: PostStatus
    authorId: ID
    search: String
    orderBy: PostOrderBy = CREATED_AT
    orderDirection: OrderDirection = DESC
  ): PostConnection!
}

enum PostStatus { DRAFT PUBLISHED ARCHIVED }
enum PostOrderBy { CREATED_AT UPDATED_AT TITLE }
enum OrderDirection { ASC DESC }
```

## Computed fields

```graphql
type User {
  firstName: String!
  lastName: String!
  fullName: String!        # computed in a field resolver
  postCount: Int!          # count query, does not load all posts
}

type Post {
  likeCount: Int!
  isLikedByViewer: Boolean!   # depends on the authenticated principal
}
```

## Subscriptions

```graphql
type Subscription {
  postAdded(authorId: ID): Post!
  orderStatusChanged(orderId: ID!): Order!
}
```

Arguments define the topic scope; the server filters events by them and authorizes the subscriber for that scope.

## Custom scalars and directives

```graphql
scalar DateTime   # RFC 3339 string
scalar Email
scalar URL
scalar Money      # integer minor units plus currency, or a decimal string

directive @auth(requires: Role = USER) on FIELD_DEFINITION

enum Role { USER MODERATOR ADMIN }

type Mutation {
  deleteUser(id: ID!): DeleteUserPayload! @auth(requires: ADMIN)
}
```

Scalars validate in `parseValue` and `parseLiteral` and reject bad input with `BAD_USER_INPUT`. Avoid a catch-all `JSON` scalar for anything clients depend on; it removes type safety. A directive only marks intent: enforcement must run on every path, with deny as the default.

## Evolution

```graphql
# v1
type User { name: String! }

# v2: additive, backward compatible
type User { name: String!  email: String }

# v3: deprecate, keep serving, migrate clients, then remove after the cycle
type User {
  name: String! @deprecated(reason: "Use firstName and lastName; removal after 2027-06-30")
  firstName: String!
  lastName: String!
  email: String
}
```

Breaking: removing or renaming a field, type, argument or enum value; changing a field's type; output non-null to nullable; making an argument or input field required. Safe: adding fields, types, optional arguments; output nullable to non-null; deprecating.
