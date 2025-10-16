                                          # ER Diagram for Blog Database

```mermaid
erDiagram
    users {
        int id PK
        varchar email
        varchar login
        varchar password_hash
        timestamp created_at
        timestamp updated_at
    }
    
    categories {
        int id PK
        varchar name
        text description
        timestamp created_at
    }
    
    posts {
        int id PK
        int author_id FK
        varchar title
        text content
        timestamp created_at
        timestamp updated_at
    }
    
    comments {
        int id PK
        int post_id FK
        int user_id FK
        text content
        timestamp created_at
        timestamp updated_at
    }
    
    favorites {
        int user_id PK,FK
        int post_id PK,FK
        timestamp created_at
    }
    
    subscriptions {
        int subscriber_id PK,FK
        int target_user_id PK,FK
        timestamp created_at
    }
    
    post_categories {
        int post_id PK,FK
        int category_id PK,FK
    }

    users ||--o{ posts : "author"
    users ||--o{ comments : "author"
    users ||--o{ favorites : "user"
    users ||--o{ subscriptions : "subscriber"
    users ||--o{ subscriptions : "target_user"
    posts ||--o{ comments : "post"
    posts ||--o{ favorites : "post"
    posts }o--o{ categories : "categories"