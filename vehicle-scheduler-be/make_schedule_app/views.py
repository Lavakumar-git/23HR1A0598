import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_GET
from .api_client import fetch_depots
from .api_client import fetch_vehicles
from .scheduler import schedule as compute_schedule


@require_GET
def schedule_view(request):
    depot_id = request.GET.get('depotId')
    capacity_hours = float(request.GET.get('capacityHours') or request.GET.get('capacity') or 8)
    if not depot_id:
        return HttpResponseBadRequest(json.dumps({'error': 'Missing depotId query parameter'}), content_type='application/json')
    try:
        # middleware attaches request.log
        if hasattr(request, 'log'):
            try:
                request.log('backend', 'info', 'handler', f'Scheduling request for depot={depot_id} capacityHours={capacity_hours}')
            except Exception:
                pass

        depots = fetch_depots()
        deps = depots if isinstance(depots, list) else depots.get('data', [])
        depot = next((d for d in deps if str(d.get('id')) == str(depot_id) or str(d.get('depotId')) == str(depot_id)), None)
        if not depot:
            return JsonResponse({'error': f'Depot {depot_id} not found'}, status=404)

        tasks = depot.get('tasks') or depot.get('requests') or depot.get('serviceRequests') or []
        if not isinstance(tasks, list):
            return JsonResponse({'error': 'Depot tasks malformed'}, status=500)

        result = compute_schedule(tasks, capacity_hours, time_unit=0.25)

        try:
            if hasattr(request, 'log'):
                request.log('backend', 'info', 'handler', f"Schedule computed depot={depot_id} score={result['totalScore']} duration={result['totalDurationHours']}")
        except Exception:
            pass

        return JsonResponse({'depotId': depot_id, 'capacityHours': capacity_hours, 'result': result})
    except Exception as e:
        try:
            if hasattr(request, 'log'):
                request.log('backend', 'error', 'handler', f'Schedule failed depot={depot_id} error={str(e)}')
        except Exception:
            pass
        return JsonResponse({'error': str(e)}, status=500)


@require_GET
def vehicles_view(request):
    """Simple proxy to fetch vehicles from the external API and return them.

    This demonstrates usage of the logging middleware within another handler.
    """
    try:
        if hasattr(request, 'log'):
            try:
                request.log('backend', 'info', 'handler', 'Fetching vehicles list')
            except Exception:
                pass

        vehicles = fetch_vehicles()

        try:
            if hasattr(request, 'log'):
                request.log('backend', 'info', 'handler', f'Fetched vehicles count={len(vehicles) if isinstance(vehicles, list) else "?"}')
        except Exception:
            pass

        return JsonResponse({'vehicles': vehicles})
    except Exception as e:
        try:
            if hasattr(request, 'log'):
                request.log('backend', 'error', 'handler', f'Fetch vehicles failed error={str(e)}')
        except Exception:
            pass
        return JsonResponse({'error': str(e)}, status=500)


