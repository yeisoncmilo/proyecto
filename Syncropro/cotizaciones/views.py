from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from io import BytesIO
import logging

from .models import Cotizacion, Tablero, Material
from .forms import CotizacionForm

logger = logging.getLogger(__name__)


def lista_cotizaciones(request):
    cotizaciones = Cotizacion.objects.all().order_by("-id")
    return render(request, "cotizaciones/lista_cotizaciones.html", {"cotizaciones": cotizaciones})


def nueva_cotizacion(request):
    ultima_cotizacion = Cotizacion.objects.all().order_by('-id').first()
    if ultima_cotizacion and ultima_cotizacion.numero.startswith('COT-'):
        try:
            ultimo_numero = int(ultima_cotizacion.numero.split('-')[1])
            nuevo_numero = ultimo_numero + 1
        except (IndexError, ValueError):
            nuevo_numero = 1
    else:
        nuevo_numero = 1
    numero_generado = f"COT-{nuevo_numero:04d}"
    
    if request.method == "POST":
        form = CotizacionForm(request.POST)
        if form.is_valid():
            cotizacion = form.save()
            
            tablero_indices = set()
            for key in request.POST.keys():
                if key.startswith('tablero_') and '_descripcion' in key:
                    idx = key.split('_')[1]
                    tablero_indices.add(int(idx))
            
            for idx in sorted(tablero_indices):
                descripcion = request.POST.get(f'tablero_{idx}_descripcion', '').strip()
                
                if descripcion and len(descripcion) > 0:
                    valor_tablero = request.POST.get(f'tablero_{idx}_valor_tablero', 0)
                    descuento_tablero = request.POST.get(f'tablero_{idx}_descuento_tablero', 0)
                    descuento_materiales = request.POST.get(f'tablero_{idx}_descuento_materiales', 0)
                    
                    tablero = Tablero.objects.create(
                        cotizacion=cotizacion,
                        descripcion=descripcion,
                        valor_tablero=int(valor_tablero) if valor_tablero else 0,
                        descuento_tablero=int(descuento_tablero) if descuento_tablero else 0,
                        descuento_materiales=int(descuento_materiales) if descuento_materiales else 0,
                        orden=idx
                    )
                    
                    material_indices = set()
                    for key in request.POST.keys():
                        if key.startswith(f'tablero_{idx}_material_') and '_nombre' in key:
                            mat_idx = key.split('_')[3]
                            material_indices.add(int(mat_idx))
                    
                    for mat_idx in sorted(material_indices):
                        nombre = request.POST.get(f'tablero_{idx}_material_{mat_idx}_nombre', '').strip()
                        
                        if nombre and len(nombre) > 0:
                            cantidad = request.POST.get(f'tablero_{idx}_material_{mat_idx}_cantidad', 1)
                            valor_unitario = request.POST.get(f'tablero_{idx}_material_{mat_idx}_valor_unitario', 0)
                            descuento = request.POST.get(f'tablero_{idx}_material_{mat_idx}_descuento', 0)
                            
                            Material.objects.create(
                                tablero=tablero,
                                nombre=nombre,
                                cantidad=int(cantidad) if cantidad else 1,
                                valor_unitario=int(valor_unitario) if valor_unitario else 0,
                                descuento=int(descuento) if descuento else 0
                            )
            
            messages.success(request, f'Cotización {cotizacion.numero} creada exitosamente.')
            return redirect("cotizaciones:detalle", pk=cotizacion.pk)
        else:
            messages.error(request, 'Por favor corrige los errores del formulario.')
    else:
        form = CotizacionForm()
    
    return render(request, "cotizaciones/nueva_cotizacion.html", {
        "form": form,
        "numero_generado": numero_generado
    })


def detalle_cotizacion(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    tableros = cotizacion.tableros.all()
    
    return render(request, "cotizaciones/detalle_cotizacion.html", {
        "cotizacion": cotizacion,
        "tableros": tableros,
        "subtotal": cotizacion.subtotal,
        "iva": cotizacion.iva,
        "total": cotizacion.total,
    })


def editar_cotizacion(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    
    if request.method == "POST":
        form = CotizacionForm(request.POST, instance=cotizacion)
        if form.is_valid():
            form.save()
            
            cotizacion.tableros.all().delete()
            
            tablero_indices = set()
            for key in request.POST.keys():
                if key.startswith('tablero_') and '_descripcion' in key:
                    idx = key.split('_')[1]
                    tablero_indices.add(int(idx))
            
            for idx in sorted(tablero_indices):
                descripcion = request.POST.get(f'tablero_{idx}_descripcion', '').strip()
                
                if descripcion and len(descripcion) > 0:
                    valor_tablero = request.POST.get(f'tablero_{idx}_valor_tablero', 0)
                    descuento_tablero = request.POST.get(f'tablero_{idx}_descuento_tablero', 0)
                    descuento_materiales = request.POST.get(f'tablero_{idx}_descuento_materiales', 0)
                    
                    tablero = Tablero.objects.create(
                        cotizacion=cotizacion,
                        descripcion=descripcion,
                        valor_tablero=int(valor_tablero) if valor_tablero else 0,
                        descuento_tablero=int(descuento_tablero) if descuento_tablero else 0,
                        descuento_materiales=int(descuento_materiales) if descuento_materiales else 0,
                        orden=idx
                    )
                    
                    material_indices = set()
                    for key in request.POST.keys():
                        if key.startswith(f'tablero_{idx}_material_') and '_nombre' in key:
                            mat_idx = key.split('_')[3]
                            material_indices.add(int(mat_idx))
                    
                    for mat_idx in sorted(material_indices):
                        nombre = request.POST.get(f'tablero_{idx}_material_{mat_idx}_nombre', '').strip()
                        
                        if nombre and len(nombre) > 0:
                            cantidad = request.POST.get(f'tablero_{idx}_material_{mat_idx}_cantidad', 1)
                            valor_unitario = request.POST.get(f'tablero_{idx}_material_{mat_idx}_valor_unitario', 0)
                            descuento = request.POST.get(f'tablero_{idx}_material_{mat_idx}_descuento', 0)
                            
                            Material.objects.create(
                                tablero=tablero,
                                nombre=nombre,
                                cantidad=int(cantidad) if cantidad else 1,
                                valor_unitario=int(valor_unitario) if valor_unitario else 0,
                                descuento=int(descuento) if descuento else 0
                            )
            
            messages.success(request, 'Cotización actualizada exitosamente.')
            return redirect("cotizaciones:detalle", pk=cotizacion.pk)
    else:
        form = CotizacionForm(instance=cotizacion)
    
    return render(request, "cotizaciones/editar_cotizacion.html", {
        "form": form,
        "cotizacion": cotizacion
    })


def eliminar_cotizacion(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    if request.method == "POST":
        numero = cotizacion.numero
        cotizacion.delete()
        messages.success(request, f'Cotización {numero} eliminada exitosamente.')
        return redirect("cotizaciones:lista")
    return render(request, "cotizaciones/eliminar_cotizacion.html", {"cotizacion": cotizacion})


def generar_pdf_cotizacion(request, pk):
    try:
        cotizacion = get_object_or_404(Cotizacion, pk=pk)
        tableros = cotizacion.tableros.all().prefetch_related('materiales')
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="Cotizacion_{cotizacion.numero}.pdf"'
        
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=2*cm, leftMargin=2*cm,
            topMargin=2*cm, bottomMargin=2*cm,
            title=f"Cotización {cotizacion.numero}"
        )
        
        styles = getSampleStyleSheet()
        style_title = ParagraphStyle('CustomTitle', parent=styles['Heading1'], 
                                   fontSize=24, alignment=TA_CENTER, 
                                   textColor=colors.HexColor('#0d6efd'), spaceAfter=30)
        style_heading = ParagraphStyle('CustomHeading', parent=styles['Heading2'], 
                                     fontSize=14, spaceBefore=15, spaceAfter=10)
        style_normal = styles['Normal']
        
        elements = []
        
        elements.append(Paragraph("COTIZACIÓN", style_title))
        
        info_data = [
            ["Número:", cotizacion.numero],
            ["Fecha:", cotizacion.fecha.strftime("%d/%m/%Y %H:%M")],
            ["Estado:", cotizacion.get_estado_display()],
        ]
        info_table = Table(info_data, colWidths=[120, 380])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 20))
        
        elements.append(Paragraph("DATOS DEL CLIENTE", style_heading))
        cliente_data = [
            ["Nombre:", cotizacion.cliente_nombre],
            ["Razón Social:", cotizacion.razon_social or "-"],
            ["NIT:", cotizacion.nit or "-"],
            ["Teléfono:", cotizacion.telefono],
            ["Correo:", cotizacion.correo_electronico],
            ["Dirección:", cotizacion.direccion or "-"],
        ]
        cliente_table = Table(cliente_data, colWidths=[120, 380])
        cliente_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
        ]))
        elements.append(cliente_table)
        elements.append(Spacer(1, 30))
        
        elements.append(Paragraph("DETALLES DE LA COTIZACIÓN", style_heading))
        
        for i, tablero in enumerate(tableros, 1):
            elements.append(Paragraph(f"TABLERO #{i}: {tablero.descripcion or ''}", style_heading))
            
            if tablero.valor_tablero > 0:
                valor_data = [
                    ["Valor Tablero:", f"${tablero.valor_tablero:,}"],
                    ["Descuento:", f"{tablero.descuento_tablero}%"],
                    ["Subtotal:", f"${tablero.subtotal_tablero_bruto:,}"],
                ]
                valor_table = Table(valor_data, colWidths=[200, 200])
                valor_table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
                ]))
                elements.append(valor_table)
            
            materiales = tablero.materiales.all()
            if materiales.exists():
                material_data = [["Material", "Cantidad", "V. Unitario", "Desc.", "Subtotal"]]
                for material in materiales:
                    material_data.append([
                        material.nombre,
                        str(material.cantidad),
                        f"${material.valor_unitario:,}",
                        f"{material.descuento}%",
                        f"${material.subtotal:,}"
                    ])
                
                material_data.append(["", "", "", "Subtotal Materiales:", f"${tablero.subtotal_materiales:,}"])
                
                material_table = Table(material_data, colWidths=[180, 50, 70, 40, 80])
                material_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e9ecef')),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -2), 0.5, colors.grey),
                    ('FONTNAME', (-2, -1), (-1, -1), 'Helvetica-Bold'),
                    ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
                ]))
                elements.append(material_table)
            
            elements.append(Paragraph(f"<b>SUBTOTAL TABLERO #{i}: ${tablero.subtotal_tablero:,}</b>", style_normal))
            elements.append(Spacer(1, 15))
        
        elements.append(Spacer(1, 20))
        resumen_data = [
            ["SUBTOTAL GENERAL:", f"${cotizacion.subtotal:,}"],
            ["IVA (19%):", f"${cotizacion.iva:,}"],
            ["TOTAL A PAGAR:", f"${cotizacion.total:,}"],
        ]
        resumen_table = Table(resumen_data, colWidths=[400, 100])
        resumen_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
            ('LINEABOVE', (0, 0), (-1, 0), 1, colors.black),
            ('LINEABOVE', (0, -1), (-1, -1), 2, colors.HexColor('#0d6efd')),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e7f3ff')),
        ]))
        elements.append(resumen_table)
        
        elements.append(Spacer(1, 40))
        elements.append(Paragraph(
            "Gracias por su confianza. Esta cotización tiene una validez de 30 días.",
            ParagraphStyle('Mensaje', parent=style_normal, alignment=TA_CENTER, textColor=colors.grey)
        ))
        
        doc.build(elements)
        response.write(buffer.getvalue())
        buffer.close()
        return response
        
    except Exception as e:
        logger.error(f"Error generando PDF: {str(e)}")
        messages.error(request, f"Error al generar PDF: {str(e)}")
        return redirect('cotizaciones:detalle', pk=pk)