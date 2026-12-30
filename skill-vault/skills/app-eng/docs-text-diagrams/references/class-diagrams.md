# Class diagrams

Domain models, object-oriented structure, module and interface relationships.

## Classes and members

```mermaid
classDiagram
    class BankAccount {
        +String owner
        +Decimal balance
        -String accountNumber
        +deposit(amount) bool
        +withdraw(amount) bool
        +getBalance() Decimal
    }
```

- Visibility: `+` public, `-` private, `#` protected, `~` package/internal.
- Attribute: `+Type name`. Method: `+name(params) ReturnType`; a trailing `*` marks abstract (`+draw()*`), `$` marks static (`+create()$`).
- Generics use tildes, not angle brackets: `List~Order~`, `Repository~T~`.

## Relationships

| Syntax | Relationship | Meaning |
|---|---|---|
| `A <|-- B` | Inheritance | B is an A |
| `A *-- B` | Composition | A owns B; B dies with A |
| `A o-- B` | Aggregation | A has B; B can live on its own |
| `A --> B` | Association | A uses or knows B |
| `A -- B` | Link | Undirected association |
| `A ..> B` | Dependency | A depends on B (parameter, local variable) |
| `A ..|> B` | Realization | A implements interface B |
| `A .. B` | Dashed link | Loose or documentary relation |

Labels and multiplicity:

```mermaid
classDiagram
    Customer "1" --> "0..*" Order : places
    Order "1" *-- "1..*" LineItem : contains
    Author "1..*" -- "1..*" Book : writes
```

Common multiplicities: `1`, `0..1`, `0..*` (or `*`), `1..*`, `n..m`.

## Annotations

```mermaid
classDiagram
    class Repository~T~ {
        <<interface>>
        +save(entity T)
        +findById(id UUID) T
    }
    class OrderStatus {
        <<enumeration>>
        PENDING
        PAID
        SHIPPED
        CANCELLED
    }
    class Shape {
        <<abstract>>
        +draw()*
    }
```

Typical annotations: `<<interface>>`, `<<abstract>>`, `<<enumeration>>`, `<<service>>`, and in domain-driven design `<<entity>>`, `<<value object>>`, `<<aggregate root>>`.

## Example: e-commerce domain

```mermaid
classDiagram
    class Customer {
        +UUID id
        +String email
        +placeOrder(cart Cart) Order
    }
    class Order {
        <<aggregate root>>
        +UUID id
        +OrderStatus status
        +Decimal total
        +addLine(product Product, qty int)
        +cancel()
    }
    class LineItem {
        +int quantity
        +Decimal unitPrice
        +subtotal() Decimal
    }
    class Product {
        +UUID id
        +String name
        +Decimal price
        +isAvailable() bool
    }
    class OrderStatus {
        <<enumeration>>
        PENDING
        PAID
        SHIPPED
        CANCELLED
    }

    Customer "1" --> "0..*" Order : places
    Order "1" *-- "1..*" LineItem : contains
    LineItem "*" --> "1" Product : references
    Order --> OrderStatus
```

## Patterns

```mermaid
classDiagram
    class PaymentStrategy {
        <<interface>>
        +pay(amount Decimal)*
    }
    class CardPayment
    class WalletPayment
    class PaymentProcessor {
        -PaymentStrategy strategy
        +process(amount Decimal)
    }
    PaymentStrategy <|.. CardPayment
    PaymentStrategy <|.. WalletPayment
    PaymentProcessor --> PaymentStrategy : uses
```

(`<|..` is realization drawn from the interface side; `CardPayment ..|> PaymentStrategy` is the same relation written from the implementer.)

## Checklist

- [ ] Only members that matter for the point of the diagram; skip trivial getters and setters.
- [ ] Composition vs aggregation chosen deliberately (does the part die with the whole?).
- [ ] Multiplicity on every association that has a real cardinality.
- [ ] Class names match the code exactly.
- [ ] Generics written with `~`, never `<` `>`.
- [ ] At most about 7 classes per diagram; larger models split by bounded context.
