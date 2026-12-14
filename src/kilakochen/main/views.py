from flask_login import current_user, login_required
from sqlalchemy import select, exc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload

from flask import redirect, render_template, url_for, flash, request
from flask_weasyprint import HTML, render_pdf
from datetime import datetime, timedelta, date

from kilakochen.models import MealPlan, Recipe, Allergen, RecipeIngredient, Ingredient
from kilakochen.main import bp
from kilakochen.main.forms import EditDayForm
from kilakochen.utils.date_utils import get_date, get_week
from kilakochen import db


@bp.route("/")
def index():
    return render_template("index.html", page_title="Startseite")


def get_rezepte(kategorie):
    res = (
        Recipe.query.with_entities(Recipe.ID, Recipe.Titel)
        .filter(Recipe.category.has(code=kategorie))
        .order_by(Recipe.name)
        .all()
    )

    choices = [(None, "")] + [(x.ID, x.Titel) for x in res]
    return choices


@bp.route("/stats")
def stats():
    # Eager Loading für bessere Performance
    meals = {}
    meal_plans = MealPlan.query.options(
        joinedload(MealPlan.main_dish)
    ).all()
    
    for meal_plan in meal_plans:
        if meal_plan.main_dish is not None:
            if meal_plan.main_dish_id in meals:
                meals[meal_plan.main_dish_id]["count"] += 1
            else:
                meals[meal_plan.main_dish_id] = {
                    "count": 1,
                    "name": meal_plan.main_dish.name
                }
    return render_template(
        "stats.html",
        meals=meals
    )


def populate_editheuteform(plan: MealPlan, form: EditDayForm, given_date):
    if plan is not None:
        form.date.data = plan.date
        if plan.main_dish is not None:
            form.main_dish.choices = [
                (plan.main_dish.id, plan.main_dish.name)
            ] + get_rezepte("H")
        else:
            form.main_dish.choices = get_rezepte("H")

        if plan.side_dish is not None:
            form.side_dish.choices = [
                (plan.side_dish.id, plan.side_dish.name)
            ] + get_rezepte("B")
        else:
            form.side_dish.choices = get_rezepte("B")
        if plan.dessert is not None:
            form.dessert.choices = [
                (plan.dessert.id, plan.dessert.name)
            ] + get_rezepte("D")
        else:
            form.dessert.choices = get_rezepte("D")
    else:
        plan = MealPlan(date=given_date)
        form.main_dish.choices = get_rezepte("H")
        form.side_dish.choices = get_rezepte("B")
        form.dessert.choices = get_rezepte("D")
        form.date.data = given_date

    return plan, form


def get_week_plans(given_date: date) -> list[MealPlan]:
    """
    Lädt alle MealPlans für eine Woche in einem Query (Bulk-Loading).
    
    Behebt das N+1 Query Problem (P1-6).
    
    Args:
        given_date: Startdatum der Woche
        
    Returns:
        Liste mit 5 MealPlan-Objekten (Mo-Fr), fehlende Tage als leere MealPlans
    """
    given_week = get_week(given_date)
    
    # Bulk-Loading: Alle MealPlans für die Woche auf einmal laden
    # Eager Loading für Rezepte und deren Zutaten/Allergene (P1-7)
    recipe_load_options = (
        joinedload(MealPlan.main_dish)
        .joinedload(Recipe.ingredients)
        .joinedload(RecipeIngredient.ingredient)
        .joinedload(Ingredient.allergens)
    )
    
    plaene = MealPlan.query.options(
        recipe_load_options,
        joinedload(MealPlan.side_dish)
        .joinedload(Recipe.ingredients)
        .joinedload(RecipeIngredient.ingredient)
        .joinedload(Ingredient.allergens),
        joinedload(MealPlan.dessert)
        .joinedload(Recipe.ingredients)
        .joinedload(RecipeIngredient.ingredient)
        .joinedload(Ingredient.allergens),
    ).filter(
        MealPlan.date.in_(given_week)
    ).all()
    
    # In Dictionary umwandeln für schnellen Zugriff
    plan_dict = {plan.date: plan for plan in plaene}
    
    # Fehlende Tage mit leeren MealPlan-Objekten ergänzen
    for day in given_week:
        if day not in plan_dict:
            plan_dict[day] = MealPlan(date=day)
    
    return [plan_dict[day] for day in given_week]


@bp.route("/day/<string:raw_date>/edit", methods=["GET", "POST"])
@bp.route(
    "/today/edit",
    methods=["GET", "POST"],
    defaults={"raw_date": datetime.today().date()},
)
@login_required
def day_edit(raw_date: str):
    given_date = get_date(raw_date)
    plan: MealPlan = MealPlan.query.filter_by(date=given_date).one_or_none()
    if plan is None:
        plan = MealPlan(date=given_date)

    form: EditDayForm = EditDayForm(obj=plan)

    if form.validate_on_submit():
        form.populate_obj(plan)
        try:
            db.session.add(plan)
            db.session.commit()
            flash(f"Speiseplan vom {plan.date} wurde aktualisiert.", "success")
        except SQLAlchemyError as e:
            db.session.rollback()
            bp.logger.error(f"Fehler bei Speiseplan-Update ({plan.date}): {e}")
            flash(f"Es trat eine Fehler bei der Aktualisierung vom Speiseplan {plan.date} auf.", "danger")

        return redirect(url_for("main.week", raw_date=given_date))

    return render_template("edit_day.html", form=form)


@bp.get("/day/<string:raw_date>")
@bp.get("/today")
def day(raw_date=None):
    given_date = get_date(raw_date)

    data = MealPlan.query.filter_by(date=given_date).one_or_none()

    if current_user.is_authenticated and data is None:
        return redirect(url_for("main.day_edit", raw_date=given_date))
    else:
        return render_template(
            "today.html",
            date=given_date,
            page_title="Essensplan von heute",
            plan=data,
        )


@bp.route("/week/overview")
def week_overview():
    given_date = datetime.today().date()
    prefix = 3
    weeks = []
    for i in range(2 - prefix, 2 + prefix):
        tmp = get_week(given_date, i)

        weeks.append(
            {
                "kw": tmp[0].isocalendar().week,
                "year": tmp[0].isocalendar().year,
                "first": tmp[0],
                "last": tmp[-1],
            }
        )
    kw = given_date.isocalendar().week

    return render_template(
        "week_overview.html", page_title="Wochenplan", weeks=weeks, kw=kw
    )


@bp.route("/week/print/<string:raw_date>")
@bp.route("/week/print")
def print_week(raw_date=None):
    given_date = get_date(raw_date)
    kw = given_date.isocalendar().week
    
    # Bulk-Loading (P1-6)
    plaene = get_week_plans(given_date)

    overview_allergens = Allergen.query.filter(Allergen.active == True).all()

    html_string = render_template(
        "print_week.html",
        page_title="Wochenplan",
        page_orientation="landscape",
        plaene=plaene,
        kw=kw,
        overview_allergens=overview_allergens
    )
    tmp = HTML(string=html_string)
    download_filename = "Wochenplan-KW{}.pdf".format(kw)
    return render_pdf(tmp, automatic_download=True, download_filename=download_filename)


def get_allergens(recipe_id: int, short: bool = False) -> list:
    """Returns sorted list of allergens for recipe (mit Eager Loading, P1-7)"""
    data = Recipe.query.options(
        joinedload(Recipe.ingredients)
        .joinedload(RecipeIngredient.ingredient)
        .joinedload(Ingredient.allergens)
    ).filter_by(id=recipe_id).one_or_404()
    
    allergens = set()
    for recipe_ingredient in data.ingredients:
        for allergen in recipe_ingredient.ingredient.allergens:
            if short:
                allergens.add(allergen.code)
            else:
                allergens.add(allergen.name)

    return sorted(allergens)


@bp.route("/week/<string:raw_date>")
@bp.route("/week")
def week(raw_date=None):
    given_date = get_date(raw_date)
    given_week = get_week(given_date)
    kw = given_date.isocalendar().week
    previous_week = given_week[0] + timedelta(weeks=-1)
    next_week = given_week[0] + timedelta(weeks=1)

    # Bulk-Loading statt N+1 Queries (P1-6)
    plaene = get_week_plans(given_date)

    overview_allergens = Allergen.query.filter(Allergen.active == True).all()

    return render_template(
        "week.html",
        page_title="Wochenplan",
        plaene=plaene,
        kw=kw,
        previous=previous_week,
        next=next_week,
        overview_allergens=overview_allergens
    )


@bp.route("/week/edit/<string:raw_date>", methods=["GET", "POST"])
@bp.route(
    "/week/edit",
    methods=["GET", "POST"],
    defaults={"raw_date": datetime.today().date()},
)
@login_required
def edit_week(raw_date):
    given_date = get_date(raw_date)
    given_week = get_week(given_date)
    kw = given_date.isocalendar().week
    previous_week = given_week[0] + timedelta(weeks=-1)
    next_week = given_week[0] + timedelta(weeks=1)

    # Bulk-Loading (P1-6)
    plaene = get_week_plans(given_date)
    
    day_forms = []
    for plan in plaene:
        form = EditDayForm(prefix=f"plan_{plan.date}", obj=plan)
        day_forms.append(form)

    for day_form in day_forms:
        if day_form.submit.data:
            if day_form.validate_on_submit():
                edit_plan = None
                for find_plan in plaene:
                    if find_plan.date == day_form.date.data:
                        edit_plan = find_plan
                day_form.populate_obj(edit_plan)
                db.session.add(edit_plan)
                db.session.commit()

    return render_template(
        "edit_week.html",
        page_title="Wochenplan",
        plaene=plaene,
        forms=day_forms,
        kw=kw,
        previous=previous_week,
        next=next_week,
    )


@bp.route("/forbidden")
def forbidden():
    return render_template("errors/403.html"), 403


@bp.route("/einkaufsliste")
def einkaufsliste():
    return render_template("einkaufsliste.html", page_title="Einkaufsliste")


@bp.route("/setup-db", methods=["GET", "POST"])
def setup_db():
    # Prüfen, ob DB bereits initialisiert ist
    db_exists = False

    try:
        from kilakochen.models import User
        db.session.query(User).first()
        db_exists = True
    except exc.OperationalError:
        db_exists = False
    except Exception:
        db_exists = False

    if db_exists:
        flash("Datenbank ist bereits initialisiert.", "info")
        return redirect(url_for("main.index"))

    if request.method == "POST":
        try:
            db.create_all()
            flash("Datenbank erfolgreich initialisiert.", "success")
            return redirect(url_for("main.index"))
        except exc.SQLAlchemyError as e:
            db.session.rollback()
            flash(f"Datenbankfehler bei der Initialisierung: {e}", "danger")
        except Exception as e:
            db.session.rollback()
            flash(f"Unerwarteter Fehler bei der Initialisierung: {e}", "danger")
    
    return render_template("setup_db.html", page_title="Datenbank Setup")
