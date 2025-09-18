from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth
from datetime import datetime, date
import csv
import io
import pandas as pd
from .models import Sale
from .forms import CSVUploadForm

def upload_csv(request):
    """Handle CSV file upload and data processing"""
    if request.method == 'POST':
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            
            try:
                # Read CSV file
                decoded_file = csv_file.read().decode('utf-8')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)
                
                created_count = 0
                updated_count = 0
                errors = []
                
                for row_num, row in enumerate(reader, start=2):  # Start from 2 (header is row 1)
                    try:
                        # Parse date
                        date_str = row.get('date', '').strip()
                        if date_str:
                            # Try different date formats
                            for date_format in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']:
                                try:
                                    parsed_date = datetime.strptime(date_str, date_format).date()
                                    break
                                except ValueError:
                                    continue
                            else:
                                errors.append(f"Row {row_num}: Invalid date format '{date_str}'")
                                continue
                        else:
                            errors.append(f"Row {row_num}: Date is required")
                            continue
                        
                        # Create or update Sale object
                        sale_data = {
                            'product': row.get('product', '').strip(),
                            'category': row.get('category', '').strip(),
                            'quantity': int(row.get('quantity', 0)),
                            'price': float(row.get('price', 0)),
                            'date': parsed_date,
                        }
                        
                        order_id = row.get('order_id', '').strip()
                        if not order_id:
                            errors.append(f"Row {row_num}: Order ID is required")
                            continue
                        
                        sale, created = Sale.objects.update_or_create(
                            order_id=order_id,
                            defaults=sale_data
                        )
                        
                        if created:
                            created_count += 1
                        else:
                            updated_count += 1
                            
                    except (ValueError, TypeError) as e:
                        errors.append(f"Row {row_num}: {str(e)}")
                        continue
                
                # Show results
                if created_count or updated_count:
                    messages.success(request, f'Successfully processed {created_count} new records and updated {updated_count} existing records.')
                
                if errors:
                    error_msg = f"Encountered {len(errors)} errors:\n" + "\n".join(errors[:10])
                    if len(errors) > 10:
                        error_msg += f"\n... and {len(errors) - 10} more errors."
                    messages.warning(request, error_msg)
                
                return redirect('dashboard')
                
            except Exception as e:
                messages.error(request, f'Error processing CSV file: {str(e)}')
    else:
        form = CSVUploadForm()
    
    return render(request, 'sales_dashboard/upload_csv.html', {'form': form})

def dashboard(request):
    """Main dashboard view with analytics"""
    # Get filter parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    category = request.GET.get('category')
    
    # Base queryset
    sales = Sale.objects.all()
    
    # Apply filters
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            sales = sales.filter(date__gte=start_date)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            sales = sales.filter(date__lte=end_date)
        except ValueError:
            pass
    
    if category:
        sales = sales.filter(category=category)
    
    # Calculate KPIs
    total_revenue = sales.aggregate(
        total=Sum('quantity') * Sum('price')
    )['total'] or 0
    
    # More accurate revenue calculation
    total_revenue = sum(sale.total_amount for sale in sales)
    total_orders = sales.count()
    
    # Top 5 selling products
    top_products = sales.values('product').annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum('quantity') * Sum('price')
    ).order_by('-total_quantity')[:5]
    
    # Sales by category
    category_sales = sales.values('category').annotate(
        total_revenue=Sum('quantity') * Sum('price')
    ).order_by('-total_revenue')
    
    # Monthly sales trends
    monthly_sales = sales.annotate(
        month=TruncMonth('date')
    ).values('month').annotate(
        total_revenue=Sum('quantity') * Sum('price')
    ).order_by('month')
    
    # Get all categories for filter dropdown
    all_categories = Sale.objects.values_list('category', flat=True).distinct()
    
    context = {
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'top_products': top_products,
        'category_sales': category_sales,
        'monthly_sales': monthly_sales,
        'all_categories': all_categories,
        'current_filters': {
            'start_date': request.GET.get('start_date', ''),
            'end_date': request.GET.get('end_date', ''),
            'category': request.GET.get('category', ''),
        }
    }
    
    return render(request, 'sales_dashboard/dashboard.html', context)

def export_csv(request):
    """Export filtered sales data to CSV"""
    # Get filter parameters (same as dashboard)
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    category = request.GET.get('category')
    
    # Base queryset
    sales = Sale.objects.all()
    
    # Apply filters
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            sales = sales.filter(date__gte=start_date)
        except ValueError:
            pass
    
    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            sales = sales.filter(date__lte=end_date)
        except ValueError:
            pass
    
    if category:
        sales = sales.filter(category=category)
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="sales_export_{date.today()}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['order_id', 'product', 'category', 'quantity', 'price', 'date', 'total_amount'])
    
    for sale in sales:
        writer.writerow([
            sale.order_id,
            sale.product,
            sale.category,
            sale.quantity,
            sale.price,
            sale.date,
            sale.total_amount
        ])
    
    return response

def chart_data(request):
    """API endpoint for chart data"""
    chart_type = request.GET.get('type')
    
    if chart_type == 'category_pie':
        # Category sales data for pie chart
        category_sales = Sale.objects.values('category').annotate(
            total_revenue=Sum('quantity') * Sum('price')
        ).order_by('-total_revenue')
        
        data = {
            'labels': [item['category'] for item in category_sales],
            'data': [float(item['total_revenue'] or 0) for item in category_sales]
        }
        
    elif chart_type == 'monthly_line':
        # Monthly sales data for line chart
        monthly_sales = Sale.objects.annotate(
            month=TruncMonth('date')
        ).values('month').annotate(
            total_revenue=Sum('quantity') * Sum('price')
        ).order_by('month')
        
        data = {
            'labels': [item['month'].strftime('%Y-%m') for item in monthly_sales],
            'data': [float(item['total_revenue'] or 0) for item in monthly_sales]
        }
    else:
        data = {'labels': [], 'data': []}
    
    return JsonResponse(data)
