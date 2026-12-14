# KilaKochen - Entity-Relationship-Diagramm

Das folgende Mermaid ER-Diagramm visualisiert das Datenbankmodell der KilaKochen-Anwendung.

```mermaid
%% KilaKochen Database Schema - Entity Relationship Diagram
%% Generated from SQLAlchemy models

erDiagram
    %% ========================================
    %% ENTITIES
    %% ========================================
    
    USER {
        int id PK
        string first_name
        string given_name
        string username UK
        string password
        string email
        int level
        bool active
        datetime last_seen
        datetime created_at
        datetime updated_at
    }
    
    RECIPE_CATEGORY {
        int id PK
        string name
        string code
        bool active
    }
    
    RECIPE {
        int id PK
        string name
        string description
        bool active
        string author
        int category_id FK
        datetime created_at
        datetime updated_at
    }
    
    INGREDIENTS_GROUP {
        int id PK
        string description
        string code
        bool active
        datetime created_at
        datetime updated_at
    }
    
    INGREDIENT {
        int id PK
        string name UK
        bool active
        int group_id FK
        datetime created_at
        datetime updated_at
    }
    
    ALLERGEN {
        int id PK
        string name UK
        string(3) code
        string description
        bool active
        datetime created_at
        datetime updated_at
    }
    
    UNIT {
        int id PK
        string name UK
        string(3) code
        bool active
        datetime created_at
        datetime updated_at
    }
    
    RECIPE_INGREDIENT {
        int recipe_id PK,FK
        int ingredient_id PK,FK
        float amount
        int unit_id FK
        datetime created_at
        datetime updated_at
    }
    
    MEAL_PLAN {
        int id PK
        bool outage
        string comment
        date date
        int main_dish_id FK
        int side_dish_id FK
        int dessert_id FK
        datetime created_at
        datetime updated_at
    }
    
    %% ========================================
    %% RELATIONSHIPS
    %% ========================================
    
    %% User has no direct relationships in the model
    %% (uses Flask-Login UserMixin for authentication)
    
    %% Recipe to RecipeCategory: Many-to-One
    RECIPE ||--o{ RECIPE_CATEGORY : "belongs_to"
    
    %% Recipe to RecipeIngredient: One-to-Many
    RECIPE ||--o{ RECIPE_INGREDIENT : "has_many"
    
    %% Recipe to MealPlan: One-to-Many (through 3 foreign keys)
    RECIPE ||--o{ MEAL_PLAN : "main_dish"
    RECIPE ||--o{ MEAL_PLAN : "side_dish"
    RECIPE ||--o{ MEAL_PLAN : "dessert"
    
    %% Ingredient to IngredientsGroup: Many-to-One
    INGREDIENT ||--o{ INGREDIENTS_GROUP : "belongs_to"
    
    %% Ingredient to RecipeIngredient: One-to-Many
    INGREDIENT ||--o{ RECIPE_INGREDIENT : "has_many"
    
    %% Unit to RecipeIngredient: One-to-Many
    UNIT ||--o{ RECIPE_INGREDIENT : "used_in"
    
    %% Allergen to Ingredient: Many-to-Many (via ingredient_allergen table)
    ALLERGEN }|--o{ INGREDIENT : "has_many"
    
    %% ========================================
    %% NOTES
    %% ========================================
    
    %% TimestampMixin fields (created_at, updated_at, deleted_at, is_active)
    %% are included in User, Ingredient, Allergen, IngredientsGroup, Unit, Recipe, MealPlan
    
    %% The ingredient_allergen table is implicit in the Many-to-Many relationship
    %% between Ingredient and Allergen (defined via SQLAlchemy association table)
    
    %% Recipe.allergens is a computed property that returns unique allergens
    %% from all ingredients in the recipe
```

---

## 📊 Entitäten-Übersicht

| **Entität** | **Beschreibung** | **Felder** | **Beziehungen** |
|--------------|------------------|------------|-----------------|
| **User** | Benutzer der Anwendung | id, username, password, email, level, active, etc. | - |
| **RecipeCategory** | Kategorien für Rezepte (H=Hauptspeise, B=Beilage, D=Nachtisch) | id, name, code, active | 1:N mit Recipe |
| **Recipe** | Rezept | id, name, description, active, author, category_id | 1:N mit RecipeCategory, 1:N mit RecipeIngredient, 1:N mit MealPlan |
| **IngredientsGroup** | Gruppen von Zutaten | id, description, code, active | 1:N mit Ingredient |
| **Ingredient** | Zutat | id, name, active, group_id | 1:N mit IngredientsGroup, M:N mit Allergen, 1:N mit RecipeIngredient |
| **Allergen** | Allergen | id, name, code, description, active | M:N mit Ingredient |
| **Unit** | Einheit (g, ml, Stück, etc.) | id, name, code, active | 1:N mit RecipeIngredient |
| **RecipeIngredient** | Verbindungstabelle: Welche Zutat in welchem Rezept | recipe_id, ingredient_id, amount, unit_id | N:1 mit Recipe, N:1 mit Ingredient, N:1 mit Unit |
| **MealPlan** | Speiseplan für einen Tag | id, outage, comment, date, main_dish_id, side_dish_id, dessert_id | N:1 mit Recipe (3x) |

---

## 🔗 Beziehungs-Übersicht

### **1:N Beziehungen (One-to-Many)**
- **RecipeCategory → Recipe**: Eine Kategorie hat viele Rezepte
- **Recipe → RecipeIngredient**: Ein Rezept hat viele Zutaten
- **Ingredient → RecipeIngredient**: Eine Zutat kann in vielen Rezepten vorkommen
- **Unit → RecipeIngredient**: Eine Einheit wird in vielen Rezept-Zutaten verwendet
- **IngredientsGroup → Ingredient**: Eine Gruppe enthält viele Zutaten
- **Recipe → MealPlan**: Ein Rezept kann als Hauptgericht, Beilage oder Dessert in vielen Speiseplänen vorkommen

### **M:N Beziehungen (Many-to-Many)**
- **Ingredient ↔ Allergen**: Eine Zutat kann mehrere Allergene enthalten, ein Allergen kann in vielen Zutaten vorkommen
  - *Verbindungstabelle: `ingredient_allergen` (implizit in SQLAlchemy)*

### **1:1 Beziehungen (One-to-One)**
- Keine expliziten 1:1 Beziehungen im Modell

---

## 💡 Besonderheiten

### **TimestampMixin**
Viele Entitäten erben konzeptionell von einem `TimestampMixin` (obwohl nicht explizit in allen Modellen), das folgende Felder bereitstellt:
- `created_at`: Erstellungszeitpunkt
- `updated_at`: Letzte Aktualisierung
- `deleted_at`: Löschzeitpunkt (für Soft-Delete)
- `is_active`: Aktivstatus

### **Computed Properties**
- **Recipe.allergens**: Gibt alle Allergene aller Zutaten eines Rezepts zurück (ohne Duplikate)

### **Verbindungstabellen**
- **ingredient_allergen**: SQLAlchemy Association Table für M:N Beziehung zwischen Ingredient und Allergen
- **RecipeIngredient**: Explizites Modell mit zusätzlichen Feldern (amount, unit_id)

---

## 🎯 Diagramm-Interpretation

1. **Primärschlüssel (PK)**: Eindeutige Identifikatoren (id Felder)
2. **Fremdschlüssel (FK)**: Verweise auf andere Tabellen
3. **Eindeutige Constraints (UK)**: Eindeutige Felder (username, name bei Ingredient/Allergen/Unit)
4. **Beziehungslinien**: 
   - `|o--o{` = One-to-Many
   - `}o--o{` = Many-to-Many
   - `|o--||` = One-to-One

---

*Erstellt am 14. Dezember 2025 | Basierend auf src/kilakochen/models.py*